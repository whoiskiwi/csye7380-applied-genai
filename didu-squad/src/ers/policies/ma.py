"""Multi-agent policy: the Python orchestrator that runs the five agent types each minute.

Flow per minute (numbers match the workflow figure):
  ①–③  Incident Assessment ranks incidents, informs Dispatch, pre-alerts Hospital Coordination
  ④     Dispatch proposes units: idle units, a second rescue team where two patients are trapped, and empty
        ambulances it may pull from a less urgent incident to a starving one
  Ⓑ     when the plan leaves an incident worse off than a less urgent one, Incident Assessment reviews it and may
        counter, Dispatch accepts or counters back, up to 3 rounds  (no deal -> Resource Allocation)
  ⑦–⑪  Dispatch proposes destinations, Hospital Coordination asks hospitals and accepts /
        rejects / counters, up to 3 rounds         (Ⓒ no deal -> Resource Allocation)
        Loads whose outcome cannot depend on the hospital (green only; red with no in-window match) go to the
        nearest hospital that can take them, decided in code.
  ⑫ ⑬  commits go to the CAD; pool staff negotiated between hospitals via Hospital Coordination

`negotiate=False` gives MA-NoNeg: same agents, same information and actions, but Dispatch's unit plan is executed
as proposed, transport has one round and no counters, no commander, pool staff first come first served.
"""
from __future__ import annotations

from collections import Counter

from ers.agents import tools as T
from ers.agents.runtime import AgentRuntime, prompt
from ers.agents.schemas import (AdmissionDecisionsOutput, AssessmentOutput, DispatchUnitsOutput, HospitalReport,
                                PoolPlanOutput, PoolReply, RulingOutput, TransportProposalsOutput,
                                TransportRepliesOutput, UnitReplyOutput, UnitReviewOutput)
from ers.config import assumptions
from ers.env.actions import AllocatePoolStaff, AssignUnits, CommitTransport, ReassignUnit, SetPriority
from ers.env.entities import Color, PatientStatus, UnitStatus
from ers.env.outcomes import window_deadline
from ers.messaging.schema import MessageBus
from ers.policies.b1_rules import choose_hospital, incident_rank
from ers.policies.common import admissible, ambulances_short, pick_load, teams_short, trips_needed

COLORS = ("red", "yellow", "green")


# lower is better; match_in_window and match are the same tier (match is the label for loads without red)
SUIT_RANK = {"match_in_window": 0, "match": 0, "match_late": 1, "acceptable_not_match": 2, "cannot_take": 9}


def _rank(opts: dict, hid: str) -> int:
    return SUIT_RANK.get(opts.get(hid, {}).get("suitability"), 9)


class MultiAgentPolicy:
    def __init__(self, negotiate: bool = True, backend: str | None = None, cache_mode: str | None = None,
                 report_ttl: int = 20):
        self.negotiate = negotiate
        self.name = "MA" if negotiate else "MA-NoNeg"
        self.rt = AgentRuntime(backend, cache_mode)
        self.max_rounds = assumptions()["negotiation"]["max_rounds"]
        self.scene_time = assumptions()["units"]["scene_time_min"]
        self.report_ttl = report_ttl
        self.bus: MessageBus | None = None
        self.decisions: list[dict] = []
        self.reports: dict[str, dict] = {}
        self.pre_alerts: dict[str, dict] = {}
        self._assessed_calls: set[str] = set()
        self._assessed_triage: set[str] = set()
        self.fallbacks = 0
        self.escalations = 0
        self.conflicts = 0
        self.rounds_used: list[int] = []
        self._last_unit_sig = None
        self.partial_fills = 0
        self._last_unit_t = -99
        self.unit_negotiations = 0
        self.unit_rounds_total = 0
        self.unit_outcomes: Counter = Counter()
        self.neutral_loads = 0
        self.redirects = 0
        self.accept_mismatch = 0

    # ------------------------------------------------------------------ public
    def model_info(self) -> dict:
        return {**self.rt.info(), "negotiate": self.negotiate}

    def stats(self) -> dict:
        return {"llm_calls": self.rt.calls, "llm_failures": self.rt.failures, "llm_retries": self.rt.retries,
                "rule_retries": self.rt.soft_retries, "rule_violations_kept": self.rt.soft_violations,
                "fallbacks": self.fallbacks, "partial_fills": self.partial_fills, "fallback_rate": round(self.fallbacks / max(1, self.rt.calls), 4),
                "tokens_in": self.rt.tokens_in, "tokens_out": self.rt.tokens_out,
                "agent_escalations": self.escalations, "redirects": self.redirects, "accept_mismatch": self.accept_mismatch, "allocation_conflicts": self.conflicts,
                "mean_rounds": round(sum(self.rounds_used) / len(self.rounds_used), 2) if self.rounds_used else 0,
                "unit_negotiations": self.unit_negotiations,
                "unit_mean_rounds": round(self.unit_rounds_total / self.unit_negotiations, 2) if self.unit_negotiations else 0,
                "unit_outcomes": dict(self.unit_outcomes), "neutral_loads": self.neutral_loads,
                "calls_per_agent": dict(self.rt.per_agent), "rule_log": list(self.rt.rule_log)}

    def decide(self, sim) -> list:
        if self.bus is None:
            self.bus = MessageBus(sim)
        self._assess(sim)
        self._dispatch_units(sim)
        self._transport(sim)
        self._staff_pool(sim)
        return []

    # ------------------------------------------------------------------ helpers
    def _run(self, key, name, instr, out_type, task, tools=None, validate=None, soft=None):
        return self.rt.run(key, name, instr, out_type, task, tools, validate, soft)

    def _fallback(self, sim, what: str):
        self.fallbacks += 1
        sim.log("fallback", what=what)

    @staticmethod
    def _counts(inc) -> dict:
        if inc.triaged:
            left = [p for p in inc.patients if p.status != PatientStatus.DECEASED]
            return {c: sum(p.true_color.value == c for p in left) for c in COLORS}
        return {c: inc.reported_colors.get(c, 0) for c in COLORS}

    # ------------------------------------------------------------------ ①–③ incident assessment
    def _assess(self, sim):
        active = sim.active_incidents()
        new_calls = [i for i in active if i.id not in self._assessed_calls]
        new_triage = [i for i in active if i.triaged and i.id not in self._assessed_triage]
        if not new_calls and not new_triage:
            return
        rows = []
        for i in active:
            c = self._counts(i)
            ambs, teams = sim.units_at(i)
            rows.append({"id": i.id, "type": i.type, "t_call": i.t_call, "dispatch_code": i.dispatch_code,
                         "triaged": i.triaged, "victims": sum(c.values()), **c, "waited": sim.t - i.t_call,
                         "units_assigned": len(ambs) + len(teams),
                         "needs_pre_alert": (i in new_calls or i in new_triage) and sum(c.values()) >= 3,
                         "just_triaged": i in new_triage})
        ids = {r["id"] for r in rows}

        def check(o: AssessmentOutput):
            got = set(o.ranking) & ids
            if len(got) < max(1, len(ids) / 2):
                return f"priorities must rank every incident; missing {sorted(ids - got)}"
            return None

        out = self._run("IncidentAssessment", "IncidentAssessment", prompt("incident_assessment"), AssessmentOutput,
                        {"task": "assess", "t": sim.t, "incident_ids": sorted(ids), "incidents": rows},
                        T.incident_assessment_tools(sim), check)
        if out is None:
            self._fallback(sim, "assess")
            ranked = sorted(active, key=lambda i: incident_rank(sim, i))
            out = AssessmentOutput(ranking=[], critical=[], pre_alerts=[], escalations=[])
            prio = {i.id: k + 1 for k, i in enumerate(ranked)}
        else:
            # agent's ranking first; incidents it left out follow in rule order
            ranked = [iid for iid in out.ranking if iid in ids]
            ranked = list(dict.fromkeys(ranked))
            missing = [i.id for i in sorted(active, key=lambda i: incident_rank(sim, i)) if i.id not in ranked]
            if missing:
                self.partial_fills += 1
            prio = {iid: k + 1 for k, iid in enumerate(ranked + missing)}
        for i in active:
            sim.submit(SetPriority(i.id, int(prio.get(i.id, 99)), by="IncidentAssessment"))
            if i in new_calls or i in new_triage:
                self.bus.send("IncidentAssessment", "Dispatch", "INFORM", f"priority {prio.get(i.id)} for {i.id}",
                              incident_id=i.id, payload={"priority": prio.get(i.id)})
        for a in out.pre_alerts:
            if a.incident_id in ids:
                self.pre_alerts[a.incident_id] = {"red": a.expected_red, "yellow": a.expected_yellow,
                                                  "green": a.expected_green}
                self.bus.send("IncidentAssessment", "HospitalCoordination", "INFORM",
                              f"pre-alert {a.incident_id}: {a.expected_red}R {a.expected_yellow}Y {a.expected_green}G",
                              incident_id=a.incident_id, payload=self.pre_alerts[a.incident_id])
        self._assessed_calls |= {i.id for i in new_calls}
        self._assessed_triage |= {i.id for i in new_triage}
        for e in out.escalations:
            if e.incident_id in ids:
                self.bus.send("IncidentAssessment", "ResourceAllocation", "INFORM", f"escalation: {e.reason}",
                              incident_id=e.incident_id, reason_code="ESCALATION")
                if self.negotiate:
                    self.escalations += 1
                    plan = self._units_ruling(sim, None, f"escalation of {e.incident_id}: {e.reason}")
                    if plan:
                        self._execute_units(sim, plan, "ResourceAllocation")

    # ------------------------------------------------------------------ ④ dispatch units, Ⓑ unit negotiation (full MA)
    def _urgent(self, sim, inc) -> bool:
        """Code E, or red patients (reported before triage, true after)."""
        return inc.dispatch_code == "E" or self._counts(inc)["red"] > 0

    def _starving(self, sim, inc) -> bool:
        """Urgent, a critical patient could leave now or soon, and no empty ambulance is there or on the way."""
        ambs, _ = sim.units_at(inc)
        if not self._urgent(sim, inc) or any(not a.patient_ids for a in ambs):
            return False
        if not inc.triaged:
            return True
        return any(p.true_color == Color.RED and p.status in (PatientStatus.READY, PatientStatus.EXTRICATING)
                   for p in inc.patients)

    @staticmethod
    def _movable_row(sim, w, inc) -> dict:
        amb = w["amb"]
        row = {"unit_id": amb.id, "eta": sim.geo.travel_time(sim.position(amb), inc.location), "als": amb.als,
               "reassignable": True, "currently_at": w["incident"].id,
               "current_incident_priority": w["incident"].priority or 99, "why_free": w["why"]}
        if w["why"] == "waiting_for_extrication":
            row.update(trapped_left=w["trapped_left"], red_trapped=w["red_trapped"],
                       next_freed_in_min=w["next_freed_in_min"])
        elif w["why"] == "en_route_to_less_urgent":
            row["minutes_to_current_incident"] = w["minutes_left"]
        return row

    def _unit_task(self, sim):
        """Incidents that still need units, each with its candidates. Idle units are candidates everywhere; an
        ambulance already assigned elsewhere is a candidate only for a starving incident more urgent than its own."""
        idle_a, idle_t = sim.idle_ambulances(), sim.idle_teams()
        waiting = self._waiting_units(sim)
        rows = []
        for i in sorted(sim.active_incidents(), key=lambda i: (i.priority or 99, i.t_call)):
            short, tshort = ambulances_short(sim, i), teams_short(sim, i)
            if short <= 0 and tshort <= 0:
                continue
            prio, starving = i.priority or 99, self._starving(sim, i)
            amb = []
            if short > 0:
                amb = [{"unit_id": u.id, "eta": sim.geo.travel_time(u.location, i.location), "als": u.als}
                       for u in sorted(idle_a, key=lambda u: sim.geo.travel_time(u.location, i.location))[:4]]
                if starving:
                    movable = [w for w in waiting if w["incident"].id != i.id and (w["incident"].priority or 99) > prio]
                    movable.sort(key=lambda w: sim.geo.travel_time(sim.position(w["amb"]), i.location))
                    amb += [self._movable_row(sim, w, i) for w in movable[:3]]
            teams = [{"unit_id": u.id, "eta": sim.geo.travel_time(u.location, i.location)}
                     for u in sorted(idle_t, key=lambda u: sim.geo.travel_time(u.location, i.location))[:2]] \
                if tshort > 0 else []
            if not amb and not teams:
                continue
            c = self._counts(i)
            rows.append({"id": i.id, "priority": prio, "dispatch_code": i.dispatch_code, "type": i.type, **c,
                         "urgent": self._urgent(sim, i), "starving": starving, "waited": sim.t - i.t_call,
                         "ambulances_short": short, "teams_short": tshort,
                         "ambulance_candidates": amb, "team_candidates": teams})
        if not rows:
            return None
        return {"t": sim.t, "idle_ambulances": len(idle_a), "idle_teams": len(idle_t), "incidents": rows}

    def _valid_assignments(self, sim, assignments, task):
        """Keep only usable units: idle units for any listed incident, a reassignable ambulance only for the incident
        that lists it, every unit once."""
        rows = {r["id"]: r for r in task["incidents"]}
        idle_a = {u.id for u in sim.idle_ambulances()}
        idle_t = {u.id for u in sim.idle_teams()}
        used, ok = set(), []
        for a in assignments:
            r = rows.get(a.incident_id)
            if r is None:
                continue
            movable = {c["unit_id"] for c in r["ambulance_candidates"] if c.get("reassignable")}
            ambs = [u for u in dict.fromkeys(a.ambulance_ids) if (u in idle_a or u in movable) and u not in used]
            teams = [u for u in dict.fromkeys(a.team_ids) if u in idle_t and u not in used]
            used.update(ambs + teams)
            if ambs or teams:
                ok.append((a.incident_id, ambs, teams, a.reason))
        return ok

    @staticmethod
    def _plan_json(plan) -> list[dict]:
        return [{"incident_id": i, "ambulance_ids": a, "team_ids": t} for i, a, t, _ in plan]

    @staticmethod
    def _plan_text(plan) -> str:
        return "; ".join(f"{i}<-{','.join(a + t)}" for i, a, t, _ in plan) or "no units"

    @staticmethod
    def _same_plan(p, q) -> bool:
        def canon(plan):
            return {(i, frozenset(a), frozenset(t)) for i, a, t, _ in plan}
        return canon(p) == canon(q)

    @staticmethod
    def _unit_issues(task, plan) -> list[str]:
        """Where a plan leaves an incident worse off than a less urgent one (what Incident Assessment reviews)."""
        rows = {r["id"]: r for r in task["incidents"]}
        got = {iid: (a, t) for iid, a, t, _ in plan}
        used = {u for _, a, t, _ in plan for u in a + t}
        issues = []
        for r in task["incidents"]:
            ambs, teams = got.get(r["id"], ([], []))
            if r["ambulances_short"] > 0 and not ambs:
                less = [iid for iid, a, _, _ in plan if a and rows[iid]["priority"] > r["priority"]]
                spare = [c["unit_id"] for c in r["ambulance_candidates"] if c["unit_id"] not in used]
                if less:
                    issues.append(f"{r['id']} (priority {r['priority']}) gets no ambulance while less urgent {less} get one")
                elif r["starving"] and spare:
                    issues.append(f"{r['id']} is starving (urgent, no ambulance coming) and gets none; "
                                  f"unused candidates {spare}")
            if r["urgent"] and ambs:
                eta = {c["unit_id"]: c["eta"] for c in r["ambulance_candidates"]}
                best = min(eta.get(u, 999) for u in ambs)
                closer = [u for iid, a, _, _ in plan if rows[iid]["priority"] > r["priority"] for u in a
                          if eta.get(u, 999) < best - 2]
                if closer:
                    issues.append(f"{closer} are closer to urgent {r['id']} but go to less urgent incidents")
            if r["teams_short"] > len(teams) and any(c["unit_id"] not in used for c in r["team_candidates"]):
                issues.append(f"{r['id']} needs {r['teams_short']} more rescue team(s) and an idle one is unused")
        return issues

    @staticmethod
    def _redirect_violations(plan, task) -> list[str]:
        """Redirect rule shared by every prompt: only to a more urgent incident (guaranteed by the candidate lists),
        and never a unit waiting for an extrication that ends within 15 minutes."""
        cands = {(r["id"], c["unit_id"]): c for r in task["incidents"] for c in r["ambulance_candidates"]}
        bad = []
        for iid, ambs, _, _ in plan:
            for u in ambs:
                c = cands.get((iid, u))
                if c and c.get("why_free") == "waiting_for_extrication" and c.get("next_freed_in_min") is not None \
                        and c["next_freed_in_min"] <= 15:
                    bad.append(f"{u}: the next patient at {c['currently_at']} is freed in {c['next_freed_in_min']} "
                               f"min, so keep it there")
        return bad

    def _execute_units(self, sim, plan, by, thread=None):
        for iid, ambs, teams, _ in plan:
            idle = [u for u in ambs if sim.ambulances[u].status == UnitStatus.IDLE]
            moved = [u for u in ambs if u not in idle]
            if idle or teams:
                self.bus.send(by, "CAD", "PROPOSE" if by == "Dispatch" else "COMMIT", f"send {idle + teams} to {iid}",
                              incident_id=iid, payload={"ambulances": idle, "teams": teams}, thread_id=thread,
                              reason_code="OK" if by == "Dispatch" else "HIGHER_PRIORITY")
                sim.submit(AssignUnits(iid, idle, teams, by=by))
            for u in moved:
                src = sim.ambulances[u].incident_id
                if sim.submit(ReassignUnit(u, iid, by=by)).ok:
                    self.redirects += 1
                    self.bus.send(by, "CAD", "COMMIT", f"redirect {u} from {src} to {iid}", incident_id=iid,
                                  payload={"ambulance_id": u, "from_incident": src}, thread_id=thread,
                                  reason_code="HIGHER_PRIORITY")

    def _dispatch_units(self, sim):
        task = self._unit_task(sim)
        if task is None:
            return
        # ask again when the situation changed, or after 2 minutes if Dispatch left idle candidates unused
        idle_cands = any(not c.get("reassignable") for r in task["incidents"] for c in r["ambulance_candidates"]) \
            or any(r["team_candidates"] for r in task["incidents"])
        sig = (tuple(u.id for u in sim.idle_ambulances()), tuple(u.id for u in sim.idle_teams()),
               tuple((r["id"], r["ambulances_short"], r["teams_short"], r["priority"],
                      tuple(c["unit_id"] for c in r["ambulance_candidates"] if c.get("reassignable")))
                     for r in task["incidents"]))
        if sig == self._last_unit_sig and (not idle_cands or sim.t - self._last_unit_t < 2):
            return
        self._last_unit_sig, self._last_unit_t = sig, sim.t
        out = self._run("Dispatch", "Dispatch", prompt("dispatch_units"), DispatchUnitsOutput,
                        {"task": "dispatch_units", **task}, T.dispatch_tools(sim),
                        soft=lambda o: "; ".join(self._redirect_violations(
                            self._valid_assignments(sim, o.assignments, task), task)[:3]) or None)
        if out is None:
            self._fallback(sim, "dispatch_units")
            self._rule_dispatch(sim)
            return
        plan = self._valid_assignments(sim, out.assignments, task)
        issues = self._unit_issues(task, plan)
        if out.conflict:
            issues.insert(0, f"Dispatch reports a conflict: {out.conflict_note}")
        if issues:
            self.conflicts += 1
        by, thread = "Dispatch", None
        if issues and self.negotiate:
            plan, by, thread = self._negotiate_units(sim, task, plan, issues)
        self._execute_units(sim, plan, by, thread)

    def _negotiate_units(self, sim, task, plan, issues):
        """Ⓑ Incident Assessment reviews Dispatch's plan and may counter; Dispatch accepts or counters back; after
        max_rounds without agreement the commander rules. Returns (plan to execute, who decided, thread)."""
        thread = self.bus.new_thread()
        self.unit_negotiations += 1
        counter = None
        for rnd in range(1, self.max_rounds + 1):
            self.unit_rounds_total += 1
            self.bus.send("Dispatch", "IncidentAssessment", "PROPOSE", f"units: {self._plan_text(plan)}",
                          payload={"plan": self._plan_json(plan)}, thread_id=thread, round=rnd)

            def review_rules(o, plan=plan):
                if o.verdict == "ACCEPT":
                    idle_left = [s for s in self._unit_issues(task, plan) if "starving" in s and "unused" in s]
                    return f"the plan leaves a starving incident without a unit: {idle_left[0]}" if idle_left else None
                mine = self._valid_assignments(sim, o.assignments, task)
                bad = self._redirect_violations(mine, task)
                bad += [s for s in self._unit_issues(task, mine) if "while less urgent" in s]
                return "; ".join(bad[:3]) or None

            rev = self._run("IncidentAssessment", "IncidentAssessment", prompt("incident_assessment"), UnitReviewOutput,
                            {"task": "unit_review", "t": sim.t, "round": rnd, "issues": issues,
                             "dispatch_plan": self._plan_json(plan), "incidents": task["incidents"]},
                            T.incident_assessment_tools(sim), soft=review_rules)
            if rev is None:
                self._fallback(sim, "unit_review")
                return plan, "Dispatch", thread
            mine = self._valid_assignments(sim, rev.assignments, task) if rev.verdict == "COUNTER" else []
            if not mine or self._same_plan(mine, plan):
                self.bus.send("IncidentAssessment", "Dispatch", "ACCEPT", f"plan accepted: {rev.rationale}",
                              thread_id=thread, round=rnd, reason_code="OK")
                self.unit_outcomes["dispatch_plan" if rnd == 1 else "dispatch_counter"] += 1
                return plan, "Dispatch" if rnd == 1 else "Dispatch+IncidentAssessment", thread
            counter = mine
            self.bus.send("IncidentAssessment", "Dispatch", "COUNTER", f"units: {self._plan_text(counter)}: {rev.rationale}",
                          payload={"plan": self._plan_json(counter)}, thread_id=thread, round=rnd,
                          reason_code=rev.reason_code)

            def reply_rules(o, plan=plan, counter=counter):
                if o.verdict == "ACCEPT":
                    return None
                cands = {(r["id"], c["unit_id"]): c for r in task["incidents"] for c in r["ambulance_candidates"]}
                close = [u for iid, a, _, _ in counter for u in a
                         if (cands.get((iid, u)) or {}).get("minutes_to_current_incident", 99) <= 3]
                e_ids = {r["id"] for r in task["incidents"] if r["dispatch_code"] == "E"}
                lost_e = [iid for iid, a, t, _ in plan if iid in e_ids and (a or t)
                          and not any(j == iid and (b or s) for j, b, s, _ in counter)]
                if close or lost_e:
                    return None
                return "the counter pulls no ambulance that is 3 minutes or less from its call and leaves no code E " \
                       "incident without a unit, so ACCEPT it"

            rep = self._run("Dispatch", "Dispatch", prompt("dispatch_units"), UnitReplyOutput,
                            {"task": "unit_reply", "t": sim.t, "round": rnd, "own_plan": self._plan_json(plan),
                             "counter_plan": self._plan_json(counter), "counter_reason": rev.rationale,
                             "incidents": task["incidents"]}, T.dispatch_tools(sim), soft=reply_rules)
            if rep is None:
                self._fallback(sim, "unit_reply")
            back = self._valid_assignments(sim, rep.assignments, task) if rep and rep.verdict == "COUNTER" else []
            if not back or self._same_plan(back, counter):
                self.bus.send("Dispatch", "IncidentAssessment", "ACCEPT", "counter accepted", thread_id=thread,
                              round=rnd, reason_code="OK")
                self.unit_outcomes["ia_counter"] += 1
                return counter, "Dispatch+IncidentAssessment", thread
            self.bus.send("Dispatch", "IncidentAssessment", "COUNTER", f"units: {self._plan_text(back)}: {rep.rationale}",
                          payload={"plan": self._plan_json(back)}, thread_id=thread, round=rnd,
                          reason_code=rep.reason_code)
            plan, issues = back, self._unit_issues(task, back)
        # no agreement: the commander rules on both positions
        self.bus.send("IncidentAssessment", "ResourceAllocation", "REQUEST",
                      f"no agreement on units after {self.max_rounds} rounds", thread_id=thread, reason_code="ESCALATION")
        self.escalations += 1
        ruling = self._units_ruling(sim, task, "Dispatch and Incident Assessment disagree", thread, plan, counter)
        if ruling:
            self.unit_outcomes["ruling"] += 1
            return ruling, "ResourceAllocation", thread
        self.unit_outcomes["dispatch_plan_after_failed_ruling"] += 1
        return plan, "Dispatch", thread

    def _units_ruling(self, sim, task, note, thread=None, proposal=None, counter=None):
        """The commander's unit plan (validated), or None."""
        task = task or self._unit_task(sim)
        if task is None:
            return None
        conflict = {"kind": "units", "note": note, "dispatch_proposal": self._plan_json(proposal or []),
                    "ia_counter": self._plan_json(counter or [])}
        out = self._run("ResourceAllocation", "ResourceAllocation", prompt("resource_allocation"), RulingOutput,
                        {"task": "ruling", **conflict, **task}, T.resource_allocation_tools(conflict),
                        soft=lambda o: "; ".join(self._redirect_violations(
                            self._valid_assignments(sim, o.unit_assignments, task), task)[:3]) or None)
        if out is None:
            self._fallback(sim, "ruling_units")
            return None
        ruling = self._valid_assignments(sim, out.unit_assignments, task)
        if thread and ruling:
            self.bus.send("ResourceAllocation", "Dispatch", "INFORM", f"ruling: {self._plan_text(ruling)}: {out.rationale}",
                          thread_id=thread, reason_code="HIGHER_PRIORITY")
        return ruling or None

    def _waiting_units(self, sim):
        """Assigned ambulances that carry nobody and could be moved to a more urgent incident:
        - surplus: an incident keeps as many empty ambulances as it still needs trips (the closest ones);
        - waiting_for_extrication: a kept ambulance on scene while every patient left there is still trapped; the
          prompts show how long the next one is expected to stay trapped;
        - en_route_to_less_urgent: a kept ambulance still driving to an incident without red patients or code E."""
        out = []
        for inc in sim.active_incidents():
            ambs, teams = sim.units_at(inc)
            empty = [a for a in ambs if not a.patient_ids and a.status.value in ("en_route", "on_scene")]
            if any(a.status.value == "on_scene" for a in empty) and \
                    any(p.status == PatientStatus.READY for p in inc.patients):
                continue                                  # patients are ready to load right now
            empty.sort(key=lambda a: sim.geo.travel_time(sim.position(a), inc.location))
            keep = trips_needed(sim, inc)
            left = [p for p in inc.patients if p.status in (PatientStatus.WAITING, PatientStatus.TRAPPED,
                                                            PatientStatus.EXTRICATING, PatientStatus.READY)]
            trapped_only = inc.triaged and left and all(p.status in (PatientStatus.TRAPPED, PatientStatus.EXTRICATING)
                                                        for p in left)
            urgent = self._urgent(sim, inc)
            busy = [t.busy_until - sim.t for t in teams if t.busy_until is not None and t.busy_until >= sim.t]
            for i, amb in enumerate(empty):
                if i >= keep:
                    why = "surplus_on_scene" if amb.status.value == "on_scene" else "surplus_en_route"
                elif trapped_only and amb.status.value == "on_scene":
                    why = "waiting_for_extrication"
                elif amb.status.value == "en_route" and not urgent:
                    why = "en_route_to_less_urgent"
                else:
                    continue
                out.append({"amb": amb, "why": why, "incident": inc,
                            "trapped_left": len(left) if why == "waiting_for_extrication" else 0,
                            "red_trapped": sum(p.true_color == Color.RED for p in left) if why == "waiting_for_extrication" else 0,
                            # minutes until the next trapped patient is free; None = no rescue team working yet
                            "next_freed_in_min": min(busy) if busy and why == "waiting_for_extrication" else None,
                            "minutes_left": max(0, (amb.busy_until or sim.t) - sim.t) if amb.status.value == "en_route" else 0})
        return out

    def _rule_dispatch(self, sim):
        idle_a, idle_t = sim.idle_ambulances(), sim.idle_teams()
        for inc in sorted(sim.active_incidents(), key=lambda i: incident_rank(sim, i)):
            teams = sorted(idle_t, key=lambda u: sim.geo.travel_time(u.location, inc.location))[:teams_short(sim, inc)]
            idle_t = [u for u in idle_t if u not in teams]
            n = ambulances_short(sim, inc)
            ambs = sorted(idle_a, key=lambda u: sim.geo.travel_time(u.location, inc.location))[:n]
            idle_a = [u for u in idle_a if u not in ambs]
            if ambs or teams:
                sim.submit(AssignUnits(inc.id, [u.id for u in ambs], [u.id for u in teams], by="Dispatch(rule)"))

    # ------------------------------------------------------------------ hospital reports (⑨ ⑩)
    def _material_change(self, sim, hid) -> bool:
        """A hospital re-posts its report only when its limits change materially (status-board style)."""
        old = self.reports[hid]["max_possible"]
        new = sim.board.intake_limits(hid, sim.t)
        return any((old[c] == 0) != (new[c] == 0) or abs(old[c] - new[c]) >= 3 for c in COLORS)

    def _refresh_reports(self, sim):
        incoming_red = sum(a["red"] for iid, a in self.pre_alerts.items()
                           if not sim.incident_done(sim.incidents[iid]))
        for hid in sim.board.ids:
            r = self.reports.get(hid)
            if r and sim.t - r["t"] < self.report_ttl and not self._material_change(sim, hid):
                # keep the hospital's own reserve, applied to what it can physically take now (so it can go up again)
                lim = sim.board.intake_limits(hid, sim.t)
                r["accept"] = {c: 0 if r["divert"] else max(0, lim[c] - r["reserve"][c]) for c in COLORS}
                continue
            h, b = sim.board.hospitals[hid], sim.board
            limits = b.intake_limits(hid, sim.t)
            task = {"task": "hospital_report", "t": sim.t, "hospital_id": hid, "hospital_name": h.name,
                    "beds_free": h.beds_free, "beds_total": h.er_beds, "max_possible": limits,
                    "doctors": [{"skill": s.skill, "spare": round(s.spare(sim.t), 2)} for s in b.members(hid, "doctor")],
                    "nurse_spare": round(b.nurse_spare(hid, sim.t), 2), "expected_red_incoming": incoming_red,
                    "pool_available": {"nurses": len(b.pool_available("nurse")), "doctors": len(b.pool_available("doctor"))}}
            out = self._run("Hospital", hid, prompt("hospital", hospital_id=hid, hospital_name=h.name), HospitalReport,
                            task, T.hospital_tools(sim, hid))
            if out is None:
                self._fallback(sim, f"report_{hid}")
                out = HospitalReport(hospital_id=hid, accept_red=limits["red"], accept_yellow=limits["yellow"],
                                     accept_green=limits["green"], divert=False, reason_code="OK", request_nurses=0,
                                     request_doctors=0, note="rule fallback")
            accept = {"red": max(0, min(out.accept_red, limits["red"])),
                      "yellow": max(0, min(out.accept_yellow, limits["yellow"])),
                      "green": max(0, min(out.accept_green, limits["green"]))}
            if out.divert:
                accept = {c: 0 for c in COLORS}
            self.reports[hid] = {"t": sim.t, "hospital_id": hid, "accept": accept, "max_possible": limits,
                                 "reserve": {c: limits[c] - accept[c] for c in COLORS}, "divert": out.divert,
                                 "reason_code": out.reason_code, "note": out.note,
                                 "request_nurses": max(0, out.request_nurses), "request_doctors": max(0, out.request_doctors),
                                 "pool_handled": False}
            self.bus.send(hid, "HospitalCoordination", "INFORM",
                          f"accept R{accept['red']} Y{accept['yellow']} G{accept['green']}"
                          + (f", need {out.request_nurses} nurses" if out.request_nurses else ""),
                          payload=self.reports[hid], reason_code=out.reason_code)

    # ------------------------------------------------------------------ ⑦–⑫ transport negotiation
    def _options(self, sim, amb, load):
        opts = []
        for hid in sim.board.ids:
            h = sim.board.hospitals[hid]
            eta = sim.geo.travel_time(amb.location, h.location)
            arrive = sim.t + self.scene_time + eta
            fits = all(arrive <= (window_deadline(p, sim.incidents[p.incident_id]) or 10**9) for p in load
                       if p.true_color == Color.RED)
            cap = min(sim.board.level(hid, p.category) for p in load)
            ok_now = admissible(sim, hid, load)
            has_red = any(p.true_color == Color.RED for p in load)
            green_only = all(p.true_color == Color.GREEN for p in load)
            if green_only and cap >= 1:
                cap_label = 2                       # a green patient is served by any hospital that can treat them
            else:
                cap_label = cap
            if cap == 0 or not ok_now:
                label = "cannot_take"
            elif cap_label == 2 and (fits or not has_red):
                label = "match_in_window" if has_red else "match"
            elif cap_label == 2:
                label = "match_late"
            else:
                label = "acceptable_not_match"
            opts.append({"hospital_id": hid, "eta": eta, "capability": cap, "fits_window": fits,
                         "max_possible_ok": ok_now, "suitability": label})
        return sorted(opts, key=lambda o: (o["eta"], o["hospital_id"]))     # nearest first

    def _hold(self, sim, hid, load) -> bool:
        """Reserve a load tentatively until commit time; False if the hospital can no longer take it."""
        if not admissible(sim, hid, load):
            return False
        for p in load:
            sim.board.admit(hid, p, p.true_color, sim.t)
            self._held.append((hid, p))
        return True

    def _release_holds(self, sim):
        for hid, p in self._held:
            sim.board.release(hid, p, p.true_color)
            sim.board.hospitals[hid].patient_ids.remove(p.id)
        self._held = []

    def _transport(self, sim):
        self._held = []
        taken: set[str] = set()
        queue = []
        for amb, ready in sim.loading_queue():
            ready = [p for p in ready if p.id not in taken]
            if not ready:
                continue
            load = pick_load(sim, ready, amb.capacity)
            # the status board shows no hospital can take this load right now: the ambulance waits, nobody is asked
            if not any(sim.board.level(h, p.category) >= 1 for h in sim.board.ids for p in load) or \
                    not any(admissible(sim, h, load) for h in sim.board.ids):
                if len(load) > 1:
                    load = load[:1]
                    if not any(admissible(sim, h, load) for h in sim.board.ids):
                        continue
                else:
                    continue
            taken.update(p.id for p in load)
            queue.append((amb, load))
        if not queue:
            return
        self._refresh_reports(sim)
        room = {hid: dict(r["accept"]) for hid, r in self.reports.items()}
        rest = []
        for amb, load in queue:
            opts = self._options(sim, amb, load)          # after the commits made just before in this loop
            if self._outcome_neutral(load, opts):
                self._commit_nearest(sim, amb, load, opts, room)
            else:
                rest.append((amb, load))
        if not rest:
            return
        items = {}
        for amb, load in rest:
            colors = {c: sum(p.true_color.value == c for p in load) for c in COLORS}
            items[amb.id] = {"amb": amb, "load": load, "colors": {c: n for c, n in colors.items() if n},
                             "has_red": colors["red"] > 0, "options": self._options(sim, amb, load),
                             "incident_id": load[0].incident_id, "thread": self.bus.new_thread()}

        # ⑧ Dispatch proposes destinations
        amb_rows = [{"ambulance_id": k, "incident_id": v["incident_id"], "has_red": v["has_red"],
                     "patients": [{"id": p.id, "color": p.true_color.value, "category": p.category,
                                   "minutes_left_in_window": (window_deadline(p, sim.incidents[p.incident_id]) - sim.t)
                                   if window_deadline(p, sim.incidents[p.incident_id]) else None} for p in v["load"]],
                     "options": [{k2: o[k2] for k2 in ("hospital_id", "eta", "suitability")}
                                 for o in v["options"]]} for k, v in items.items()]

        def check_props(o: TransportProposalsOutput):
            got = {p.ambulance_id for p in o.proposals}
            return f"propose a hospital for every ambulance; missing {sorted(set(items) - got)}" if set(items) - got else None

        def role_rules(o: TransportProposalsOutput):
            """Proposal rule of the dispatch_transport prompt: nearest option that can take the load; for red
            patients the nearest match_in_window option if there is one."""
            bad = []
            for p in o.proposals:
                if p.ambulance_id not in items:
                    continue
                opts = [x for x in items[p.ambulance_id]["options"] if x["suitability"] != "cannot_take"]
                if not opts:
                    continue
                want = opts[0]
                if items[p.ambulance_id]["has_red"]:
                    want = next((x for x in opts if x["suitability"] == "match_in_window"), want)
                if p.hospital_id != want["hospital_id"]:
                    why = "the nearest match_in_window option for a red patient" \
                        if want["suitability"] == "match_in_window" and items[p.ambulance_id]["has_red"] \
                        else "the nearest option that is not cannot_take"
                    bad.append(f"{p.ambulance_id}: propose {want['hospital_id']}, {why}")
            return "; ".join(bad[:3]) or None

        out = self._run("Dispatch", "Dispatch", prompt("dispatch_transport"), TransportProposalsOutput,
                        {"task": "transport_propose", "t": sim.t, "ambulances": amb_rows}, T.dispatch_tools(sim),
                        check_props, role_rules)
        proposal: dict[str, str] = {}
        if out is None:
            self._fallback(sim, "transport_propose")
        else:
            for p in out.proposals:
                if p.ambulance_id in items and p.hospital_id in sim.board.hospitals:
                    proposal[p.ambulance_id] = p.hospital_id
                    items[p.ambulance_id]["dispatch_rationale"] = p.rationale
        for k, v in items.items():
            if k not in proposal:
                proposal[k] = choose_hospital(sim, v["amb"], v["load"]) or min(v["options"], key=lambda o: o["eta"])["hospital_id"]
            v["dispatch_proposal"] = proposal[k]
            self.bus.send("Dispatch", "HospitalCoordination", "PROPOSE",
                          f"transport {[p.id for p in v['load']]} to {proposal[k]}", incident_id=v["incident_id"],
                          payload={"ambulance_id": k, "hospital_id": proposal[k], "load": v["colors"]},
                          thread_id=v["thread"], round=1)

        final: dict[str, tuple[str, str]] = {}       # amb -> (hospital, decided_by)
        pending = dict(proposal)
        rounds = 0
        for rnd in range(1, (self.max_rounds if self.negotiate else 1) + 1):
            if not pending:
                break
            rounds = rnd
            decisions = self._admission_round(sim, items, pending, room, rnd)
            counters = {}
            for amb_id, (verdict, hid, code, why) in decisions.items():
                v = items[amb_id]
                self.bus.send("HospitalCoordination", "Dispatch", verdict, f"{verdict} {amb_id} -> {hid or '-'}: {why}",
                              incident_id=v["incident_id"], payload={"ambulance_id": amb_id, "hospital_id": hid},
                              thread_id=v["thread"], round=rnd, reason_code=code)
                v.setdefault("hc_decisions", []).append({"round": rnd, "verdict": verdict, "hospital_id": hid,
                                                         "reason_code": code, "rationale": why})
                if verdict == "ACCEPT":
                    final[amb_id] = (hid, "Dispatch+HospitalCoordination")
                    pending.pop(amb_id)
                elif not self.negotiate:
                    pending.pop(amb_id)          # MA-NoNeg: rejected loads go to the nearest hospital that can take them
                else:
                    counters[amb_id] = (verdict, hid, code)
            if not counters or not self.negotiate:
                break
            replies = self._dispatch_replies(sim, items, counters, pending)
            for amb_id, (verdict, hid, code, why) in replies.items():
                v = items[amb_id]
                self.bus.send("Dispatch", "HospitalCoordination", verdict, f"{verdict} {amb_id} -> {hid}: {why}",
                              incident_id=v["incident_id"], payload={"ambulance_id": amb_id, "hospital_id": hid},
                              thread_id=v["thread"], round=rnd, reason_code=code)
                if verdict == "ACCEPT" and hid and self._hold(sim, hid, v["load"]):
                    final[amb_id] = (hid, "HospitalCoordination counter accepted")
                    pending.pop(amb_id, None)
                    for c, n in v["colors"].items():
                        room.setdefault(hid, {}).setdefault(c, 0)
                        room[hid][c] -= n
                else:
                    pending[amb_id] = hid or pending[amb_id]
        if pending and self.negotiate:
            final.update(self._transport_ruling(sim, items, pending))
        self.rounds_used.append(rounds)
        self._release_holds(sim)

        # ⑫ commit through the CAD
        for amb_id, v in items.items():
            hid, by = final.get(amb_id, (None, None))
            if hid is None and not self.negotiate:
                hid = next((o["hospital_id"] for o in sorted(v["options"], key=lambda o: o["eta"])
                            if o["capability"] >= 1 and admissible(sim, o["hospital_id"], v["load"])), None)
                by = "nearest after rejection"
            self._commit(sim, v, hid, by, rounds)

    @staticmethod
    def _outcome_neutral(load, opts) -> bool:
        """The hospital cannot change whether this load counts as served: green patients are served at any hospital
        that can treat them, and a red patient is served nowhere when no specialty-matched hospital is reachable
        inside the window, even one that is full right now (waiting for it to free up would be a real choice, so
        that case stays with the agents). The nearest hospital then frees the ambulance soonest."""
        if all(p.true_color == Color.GREEN for p in load):
            return True
        return any(p.true_color == Color.RED for p in load) and \
            not any(o["capability"] == 2 and o["fits_window"] for o in opts)

    def _commit_nearest(self, sim, amb, load, opts, room):
        """Outcome-neutral load: the nearest hospital that can take it, within its reported limits when one is."""
        need = {c: n for c in COLORS if (n := sum(p.true_color.value == c for p in load))}
        ok = [o for o in opts if o["suitability"] != "cannot_take"]          # options are nearest first
        pick = next((o for o in ok if all(room.get(o["hospital_id"], {}).get(c, 0) >= n for c, n in need.items())),
                    ok[0] if ok else None)
        hid = pick["hospital_id"] if pick else None
        if hid:
            for c, n in need.items():
                room.setdefault(hid, {}).setdefault(c, 0)
                room[hid][c] -= n
        self.neutral_loads += 1
        v = {"amb": amb, "load": load, "options": opts, "incident_id": load[0].incident_id,
             "thread": self.bus.new_thread(), "colors": need}
        self._commit(sim, v, hid, "nearest (outcome-neutral)", 0)

    def _admission_round(self, sim, items, pending, room, rnd):
        def room_ok(hid, need):
            return all(room.get(hid, {}).get(c, 0) >= n for c, n in need.items())
        rows = [{"ambulance_id": k, "incident_id": items[k]["incident_id"], "proposed_hospital_id": hid,
                 "has_red": items[k]["has_red"], "load_colors": items[k]["colors"],
                 "options": [{"hospital_id": o["hospital_id"], "eta": o["eta"], "suitability": o["suitability"],
                              "room_ok": room_ok(o["hospital_id"], items[k]["colors"])} for o in items[k]["options"]]}
                for k, hid in pending.items()]
        reports = [{"hospital_id": hid, "accept": dict(room.get(hid, {})), "note": self.reports[hid]["note"]}
                   for hid in sim.board.ids]

        def check(o: AdmissionDecisionsOutput):
            got = {d.ambulance_id for d in o.decisions}
            return f"decide every proposal; missing {sorted(set(pending) - got)}" if set(pending) - got else None

        by_amb = {r["ambulance_id"]: {o["hospital_id"]: o for o in r["options"]} for r in rows}

        def role_rules(o: AdmissionDecisionsOutput):
            """Rules 1-3 of the hospital_coordination prompt."""
            bad = []
            for d in o.decisions:
                if d.ambulance_id not in pending:
                    continue
                opts, prop = by_amb[d.ambulance_id], pending[d.ambulance_id]
                usable = [h for h, x in opts.items() if x["room_ok"] and _rank(opts, h) < 9]
                best = min((_rank(opts, h) for h in usable), default=None)
                prop_ok = prop in usable
                should_accept = prop_ok and _rank(opts, prop) <= best
                if d.verdict == "ACCEPT" and d.hospital_id not in ("", prop):
                    bad.append(f"{d.ambulance_id}: ACCEPT must name the proposed hospital {prop}")
                elif d.verdict == "ACCEPT" and not prop_ok:
                    bad.append(f"{d.ambulance_id}: {prop} has no room_ok or cannot take this load")
                elif d.verdict in ("COUNTER", "REJECT") and should_accept:
                    bad.append(f"{d.ambulance_id}: {prop} has room and no option is strictly better, so ACCEPT")
                elif d.verdict == "COUNTER" and (d.hospital_id not in usable or _rank(opts, d.hospital_id) > best):
                    bad.append(f"{d.ambulance_id}: COUNTER must name the best-suitability option with room_ok")
                elif d.verdict == "REJECT" and self.negotiate and usable:
                    bad.append(f"{d.ambulance_id}: {usable} still have room, so COUNTER instead of REJECT")
            return "; ".join(bad[:3]) or None

        out = self._run("HospitalCoordination", "HospitalCoordination", prompt("hospital_coordination"),
                        AdmissionDecisionsOutput,
                        {"task": "admission", "t": sim.t, "round": rnd, "negotiation_allowed": self.negotiate,
                         "hospital_reports": reports, "proposals": rows},
                        T.hospital_coordination_tools(sim, {r["hospital_id"]: r for r in reports}), check, role_rules)
        decisions = {}
        if out is None:
            self._fallback(sim, "admission")
            for k, hid in pending.items():
                ok = admissible(sim, hid, items[k]["load"])
                decisions[k] = ("ACCEPT", hid, "OK", "rule fallback") if ok else ("REJECT", "", "NO_BED", "rule fallback")
        else:
            for d in out.decisions:
                if d.ambulance_id in pending:
                    verdict, hid = d.verdict, d.hospital_id
                    if verdict == "ACCEPT" and hid != pending[d.ambulance_id]:
                        # ACCEPT means the proposed hospital; naming another one is a counter-proposal
                        self.accept_mismatch += 1
                        verdict, hid = ("COUNTER", hid) if self.negotiate else ("ACCEPT", pending[d.ambulance_id])
                    if verdict == "COUNTER" and hid == pending[d.ambulance_id]:
                        verdict = "ACCEPT"                  # a counter naming the proposed hospital agrees with it
                    if verdict == "COUNTER" and not self.negotiate:
                        verdict = "REJECT"
                    decisions[d.ambulance_id] = (verdict, hid if verdict != "REJECT" else "", d.reason_code,
                                                 d.rationale)
        # hospitals' reported limits are binding: an acceptance beyond them is refused by the hospital.
        # Accepted loads are held tentatively (until commit) so later checks see them.
        for k, (verdict, hid, code, why) in list(decisions.items()):
            if verdict in ("ACCEPT", "COUNTER") and hid:
                need = items[k]["colors"]
                cap = min(sim.board.level(hid, p.category) for p in items[k]["load"]) if hid in sim.board.hospitals else 0
                if hid not in room or cap == 0 or any(room[hid].get(c, 0) < n for c, n in need.items()) \
                        or not admissible(sim, hid, items[k]["load"]):
                    self.bus.send(hid if hid in sim.board.hospitals else "CAD", "HospitalCoordination", "REJECT",
                                  f"cannot take {need} ({'reported limit' if cap else 'no capability'})",
                                  incident_id=items[k]["incident_id"], thread_id=items[k]["thread"], round=rnd,
                                  reason_code="RESERVE_FOR_CRITICAL" if cap else "CAPABILITY_MISSING")
                    decisions[k] = ("REJECT", "", "RESERVE_FOR_CRITICAL" if cap else "CAPABILITY_MISSING",
                                    "over the hospital's reported limit")
                    continue
                if verdict == "ACCEPT":
                    self._hold(sim, hid, items[k]["load"])
                    for c, n in need.items():
                        room[hid][c] -= n
        return decisions

    def _dispatch_replies(self, sim, items, counters, pending):
        rows = []
        for k, (verdict, hid, code) in counters.items():
            opt = {o["hospital_id"]: o for o in items[k]["options"]}
            rows.append({"ambulance_id": k, "own_hospital_id": pending[k], "hc_verdict": verdict,
                         "counter_hospital_id": hid, "reason_code": code, "has_red": items[k]["has_red"],
                         "counter_fits_window": opt.get(hid, {}).get("fits_window", False),
                         "own_suitability": opt.get(pending[k], {}).get("suitability"),
                         "counter_suitability": opt.get(hid, {}).get("suitability"),
                         "options": [{k2: o[k2] for k2 in ("hospital_id", "eta", "suitability")}
                                     for o in items[k]["options"]]})
        def role_rules(o: TransportRepliesOutput):
            """Reply rule of the dispatch_transport prompt: accept a counter unless it is worse for a red patient."""
            bad = []
            for r in o.replies:
                if r.ambulance_id not in counters or counters[r.ambulance_id][0] != "COUNTER":
                    continue
                opts = {x["hospital_id"]: x for x in items[r.ambulance_id]["options"]}
                hc_hid = counters[r.ambulance_id][1]
                worse = items[r.ambulance_id]["has_red"] and _rank(opts, hc_hid) > _rank(opts, pending[r.ambulance_id])
                if r.verdict == "COUNTER" and not worse:
                    bad.append(f"{r.ambulance_id}: the counter {hc_hid} is not worse for a red patient, so ACCEPT it")
                elif r.verdict == "ACCEPT" and r.hospital_id != hc_hid:
                    bad.append(f"{r.ambulance_id}: ACCEPT must name the counter-proposed hospital {hc_hid}")
            return "; ".join(bad[:3]) or None

        out = self._run("Dispatch", "Dispatch", prompt("dispatch_transport"), TransportRepliesOutput,
                        {"task": "transport_reply", "t": sim.t, "counters": rows}, T.dispatch_tools(sim),
                        soft=role_rules)
        replies = {}
        if out is None:
            self._fallback(sim, "transport_reply")
            out_list = []
        else:
            out_list = out.replies
        for r in out_list:
            if r.ambulance_id in counters:
                replies[r.ambulance_id] = (r.verdict, r.hospital_id, r.reason_code, r.rationale)
        for k, (verdict, hid, code) in counters.items():
            if k not in replies:            # default: accept a counter, keep own proposal after a rejection
                replies[k] = ("ACCEPT", hid, "OK", "default") if verdict == "COUNTER" and hid else \
                             ("COUNTER", pending[k], "WINDOW_RISK", "default")
        return replies

    def _transport_ruling(self, sim, items, pending) -> dict:
        rows = [{"ambulance_id": k, "has_red": items[k]["has_red"], "dispatch_wants": hid,
                 "hc_history": items[k].get("hc_decisions", []), "load_colors": items[k]["colors"],
                 "options": items[k]["options"]} for k, hid in pending.items()]
        thread = items[next(iter(pending))]["thread"]
        self.bus.send("HospitalCoordination", "ResourceAllocation", "REQUEST",
                      f"no agreement after {self.max_rounds} rounds for {sorted(pending)}",
                      payload={"ambulances": sorted(pending)}, thread_id=thread, reason_code="ESCALATION")
        self.escalations += 1
        self.conflicts += 1
        conflict = {"kind": "transport", "ambulances": rows}
        def role_rules(o: RulingOutput):
            """Transport rule of the resource_allocation prompt: best suitability, then shortest ETA."""
            bad = []
            for r in o.transport_rulings:
                if r.ambulance_id not in pending:
                    continue
                opts = [x for x in items[r.ambulance_id]["options"]
                        if x["max_possible_ok"] and x["suitability"] != "cannot_take"]
                if not opts:
                    continue
                best = min(SUIT_RANK[x["suitability"]] for x in opts)
                want = min((x for x in opts if SUIT_RANK[x["suitability"]] == best), key=lambda x: x["eta"])
                if r.hospital_id != want["hospital_id"]:
                    bad.append(f"{r.ambulance_id}: {want['hospital_id']} has the best suitability and the shortest ETA")
            return "; ".join(bad[:3]) or None

        out = self._run("ResourceAllocation", "ResourceAllocation", prompt("resource_allocation"), RulingOutput,
                        {"task": "ruling", "kind": "transport", "t": sim.t, "ambulances": rows},
                        T.resource_allocation_tools(conflict), soft=role_rules)
        final = {}
        if out is None:
            self._fallback(sim, "ruling_transport")
            return final
        for r in out.transport_rulings:
            if r.ambulance_id in pending and r.hospital_id in sim.board.hospitals \
                    and self._hold(sim, r.hospital_id, items[r.ambulance_id]["load"]):
                final[r.ambulance_id] = (r.hospital_id, "ResourceAllocation ruling")
                self.bus.send("ResourceAllocation", "CAD", "COMMIT", f"ruling: {r.ambulance_id} -> {r.hospital_id}",
                              payload={"ambulance_id": r.ambulance_id, "hospital_id": r.hospital_id},
                              thread_id=items[r.ambulance_id]["thread"], reason_code="ESCALATION")
        return final

    def _commit(self, sim, v, hid, by, rounds):
        amb, load = v["amb"], v["load"]
        rule_ref = choose_hospital(sim, amb, load)
        baseline = next((h for h in sorted(sim.board.ids, key=lambda h: sim.geo.travel_time(
            amb.location, sim.board.hospitals[h].location)) if admissible(sim, h, load)), None)
        res = None
        if hid:
            res = sim.submit(CommitTransport(amb.id, [p.id for p in load], hid, by="Dispatch"))
        if res is not None and not res.ok and res.reason in ("NO_STAFF", "NO_BED"):
            hid, by = None, (by or "") + " -> capacity taken this minute, waits"
        elif res is None or not res.ok:
            alt = rule_ref
            if hid:
                self._fallback(sim, f"commit_{res.reason if res else 'none'}")
            if alt:
                res2 = sim.submit(CommitTransport(amb.id, [p.id for p in load], alt, by="Dispatch(rule)"))
                if res2.ok:
                    hid, by = alt, (by or "") + " -> rule fallback"
                else:
                    hid = None
            else:
                hid = None
        if hid:
            self.bus.send("Dispatch", "CAD", "COMMIT", f"transport {[p.id for p in load]} to {hid}",
                          incident_id=v["incident_id"], payload={"ambulance_id": amb.id, "hospital_id": hid},
                          thread_id=v["thread"])
        lead = max(load, key=lambda p: (p.true_color == Color.RED, p.true_color == Color.YELLOW))
        self.decisions.append({
            "time_min": sim.t, "incident_id": v["incident_id"], "ambulance": amb.id,
            "patients": [{"id": p.id, "color": p.true_color.value, "category": p.category} for p in load],
            "lead_color": lead.true_color.value,
            "candidates": [{**{k: o[k] for k in ("hospital_id", "eta", "capability", "fits_window", "max_possible_ok")},
                            "reported_room": self.reports.get(o["hospital_id"], {}).get("accept")} for o in v["options"]],
            "dispatch_proposal": v.get("dispatch_proposal"), "dispatch_rationale": v.get("dispatch_rationale"),
            "hospital_coordination": v.get("hc_decisions", []), "final_destination": hid, "decided_by": by,
            "rounds": rounds, "rule_reference": rule_ref, "baseline": baseline, "thread": v["thread"],
            "fallback": bool(by and "fallback" in by),
        })

    # ------------------------------------------------------------------ ⑬ staff pool
    def _staff_pool(self, sim):
        b = sim.board
        requests = [r for r in self.reports.values() if not r["pool_handled"]
                    and (r["request_nurses"] > 0 or r["request_doctors"] > 0)]
        pool_n, pool_d = b.pool_available("nurse"), b.pool_available("doctor")
        if not requests or (not pool_n and not pool_d):
            return
        for r in requests:
            r["pool_handled"] = True
        thread = self.bus.new_thread()
        reqs = []
        for r in requests:
            lim = r["max_possible"]
            reqs.append({"hospital_id": r["hospital_id"], "nurses": r["request_nurses"], "doctors": r["request_doctors"],
                         "beds_free": b.hospitals[r["hospital_id"]].beds_free, "current_limits": lim,
                         "unlocks": b.hospitals[r["hospital_id"]].beds_free - lim["yellow"]})
            self.bus.send(r["hospital_id"], "HospitalCoordination", "REQUEST",
                          f"need {r['request_nurses']} nurses, {r['request_doctors']} doctors", thread_id=thread,
                          payload={"nurses": r["request_nurses"], "doctors": r["request_doctors"]}, reason_code="NO_STAFF")
        pool = {"nurses": len(pool_n), "doctors": len(pool_d)}
        if not self.negotiate:                      # MA-NoNeg: first come, first served
            plan = []
            n_left, d_left = pool["nurses"], pool["doctors"]
            for r in reqs:
                n, d = min(r["nurses"], n_left), min(r["doctors"], d_left)
                n_left, d_left = n_left - n, d_left - d
                plan.append((r["hospital_id"], n, d))
            self._apply_pool(sim, plan, "HospitalCoordination", thread)
            return
        task = {"task": "pool_plan", "t": sim.t, "pool": pool, "requests": reqs}
        out = self._run("HospitalCoordination", "HospitalCoordination", prompt("hospital_coordination"), PoolPlanOutput,
                        task, T.hospital_coordination_tools(sim, self.reports))
        if out is None:
            self._fallback(sim, "pool_plan")
            return
        plan = self._clip_pool([(a.hospital_id, a.nurses, a.doctors) for a in out.allocations
                                if a.hospital_id in sim.board.hospitals], pool)
        # requesting hospitals reply; a hospital that needs more than offered counters
        disputed = False
        for r in reqs:
            got = next(((n, d) for h, n, d in plan if h == r["hospital_id"]), (0, 0))
            self.bus.send("HospitalCoordination", r["hospital_id"], "PROPOSE", f"pool offer: {got[0]} nurses, {got[1]} doctors",
                          thread_id=thread, payload={"nurses": got[0], "doctors": got[1]}, reason_code="STAFF_POOL")
            if got[0] >= r["nurses"] and got[1] >= r["doctors"]:
                self.bus.send(r["hospital_id"], "HospitalCoordination", "ACCEPT", "offer accepted", thread_id=thread)
                continue
            rep = self._run("Hospital", r["hospital_id"], prompt("hospital", hospital_id=r["hospital_id"],
                                                                 hospital_name=b.hospitals[r["hospital_id"]].name),
                            PoolReply, {"task": "pool_reply", "hospital_id": r["hospital_id"], "offered_nurses": got[0],
                                        "offered_doctors": got[1], "requested": {"nurses": r["nurses"], "doctors": r["doctors"]},
                                        "beds_free": r["beds_free"], "pool": pool})
            if rep is None or rep.verdict == "ACCEPT":
                self.bus.send(r["hospital_id"], "HospitalCoordination", "ACCEPT", "offer accepted", thread_id=thread)
            else:
                disputed = True
                self.bus.send(r["hospital_id"], "HospitalCoordination", "COUNTER",
                              f"need at least {rep.min_nurses} nurses, {rep.min_doctors} doctors: {rep.reason}",
                              thread_id=thread, reason_code="NO_STAFF")
        if disputed and sum(r["nurses"] for r in reqs) > pool["nurses"]:
            self.bus.send("HospitalCoordination", "ResourceAllocation", "REQUEST", "staff pool dispute",
                          thread_id=thread, reason_code="ESCALATION")
            self.escalations += 1
            self.conflicts += 1
            conflict = {"kind": "pool", "pool": pool, "requests": reqs, "coordination_plan": plan}
            ro = self._run("ResourceAllocation", "ResourceAllocation", prompt("resource_allocation"), RulingOutput,
                           {"task": "ruling", "kind": "pool", "t": sim.t, "pool": pool, "requests": reqs,
                            "coordination_plan": [{"hospital_id": h, "nurses": n, "doctors": d} for h, n, d in plan]},
                           T.resource_allocation_tools(conflict))
            if ro is not None and ro.pool_allocations:
                plan = self._clip_pool([(a.hospital_id, a.nurses, a.doctors) for a in ro.pool_allocations
                                        if a.hospital_id in sim.board.hospitals], pool)
                self._apply_pool(sim, plan, "ResourceAllocation", thread)
                return
            self._fallback(sim, "ruling_pool")
        self._apply_pool(sim, plan, "HospitalCoordination", thread)

    @staticmethod
    def _clip_pool(plan, pool):
        n_left, d_left, out = pool["nurses"], pool["doctors"], []
        for h, n, d in plan:
            n, d = max(0, min(n, n_left)), max(0, min(d, d_left))
            n_left, d_left = n_left - n, d_left - d
            out.append((h, n, d))
        return out

    def _apply_pool(self, sim, plan, by, thread):
        for hid, n, d in plan:
            for s in sim.board.pool_available("nurse")[:n] + sim.board.pool_available("doctor")[:d]:
                sim.submit(AllocatePoolStaff(s.id, hid, by=by))
            if n or d:
                self.bus.send(by, "CAD", "COMMIT", f"pool staff to {hid}: {n} nurses, {d} doctors", thread_id=thread,
                              payload={"hospital_id": hid, "nurses": n, "doctors": d}, reason_code="STAFF_POOL")
