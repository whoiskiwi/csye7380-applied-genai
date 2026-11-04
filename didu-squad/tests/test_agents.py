import pytest

from ers.data.generate import build_scenario
from ers.env.simulator import Simulation
from ers.eval.metrics import compute_metrics
from ers.messaging.schema import Message
from ers.policies.ma import MultiAgentPolicy


@pytest.mark.parametrize("negotiate", [True, False])
@pytest.mark.parametrize("scenario", ["s1", "s3", "s5"])
def test_mock_agents_run_end_to_end(scenario, negotiate):
    pol = MultiAgentPolicy(negotiate=negotiate, backend="mock")
    sim = Simulation(build_scenario(scenario, 0), pol).run()
    m = compute_metrics(sim)
    assert m["not_transported"] == 0
    assert pol.rt.failures == 0
    assert sim.messages, "agents must exchange messages"
    for msg in sim.messages:                       # every message has the five required fields
        Message(**{k: v for k, v in msg.items() if k != "sim_time"}, sim_time=msg["sim_time"])
        assert msg["sender"] and msg["recipient"] and msg["message_type"] and msg["proposed_action"]
    assert pol.decisions
    assert m["cad_rejections"] == 0                  # every committed action passed the CAD rules


def test_negotiation_only_in_full_ma():
    full = MultiAgentPolicy(negotiate=True, backend="mock")
    Simulation(build_scenario("s5", 1), full).run()
    noneg = MultiAgentPolicy(negotiate=False, backend="mock")
    sim = Simulation(build_scenario("s5", 1), noneg).run()
    assert not any(m["recipient"] == "ResourceAllocation" and m["message_type"] == "REQUEST" for m in sim.messages)
    assert not any(m["message_type"] == "COUNTER" for m in sim.messages if m["sender"] == "HospitalCoordination")
    # Incident Assessment reviews unit plans only in full MA
    ia = [m for m in sim.messages if m["sender"] == "IncidentAssessment" and m["message_type"] in ("ACCEPT", "COUNTER")]
    assert not ia
    assert any(m["sender"] == "IncidentAssessment" and m["message_type"] in ("ACCEPT", "COUNTER") for m in full.bus.sim.messages)


# ---------------- round 4: unit negotiation, outcome-neutral loads, reports ----------------
from ers.env.actions import AssignUnits  # noqa: E402
from ers.env.entities import Color, Incident, Patient, PatientStatus  # noqa: E402
from ers.env.triage import vitals_for  # noqa: E402
from ers.policies.common import teams_short  # noqa: E402
from test_env import Scripted, make_scenario  # noqa: E402


def _sim(scenario=None):
    return Simulation(scenario or make_scenario(), Scripted({}))


def test_two_trapped_patients_need_two_teams():
    sc = make_scenario()
    sc.incidents[0].patients[1].needs_extrication = True        # P0 and P1 trapped
    sim = _sim(sc)
    inc = sim.incidents["I1"]
    assert teams_short(sim, inc) == 1                            # before triage: one team
    sim._first_on_scene(inc)
    assert teams_short(sim, inc) == 2
    assert sim.cad.apply(AssignUnits("I1", [], ["T1"])).ok
    assert teams_short(sim, inc) == 1
    assert teams_short(sim, sim.incidents["I2"]) == 0             # no rescue needed


def test_outcome_neutral_loads():
    green = [Patient("G", "I1", 40, "adult_trauma", None, False, Color.GREEN)]
    red = [Patient("R", "I1", 40, "adult_trauma", None, False, Color.RED)]
    for p in green + red:
        p.true_color = p.reported_color
    late = [{"capability": 2, "fits_window": False, "suitability": "match_late"},
            {"capability": 1, "fits_window": True, "suitability": "acceptable_not_match"}]
    full_now = [{"capability": 2, "fits_window": True, "suitability": "cannot_take"},
                {"capability": 1, "fits_window": True, "suitability": "acceptable_not_match"}]
    assert MultiAgentPolicy._outcome_neutral(green, full_now)
    assert MultiAgentPolicy._outcome_neutral(red, late)
    assert not MultiAgentPolicy._outcome_neutral(red, full_now)   # waiting for the matched hospital is a real choice


def test_green_load_goes_to_nearest_hospital_without_asking_agents():
    sim = _sim()
    pol = MultiAgentPolicy(backend="mock")
    pol.bus = __import__("ers.messaging.schema", fromlist=["MessageBus"]).MessageBus(sim)
    sim.t = 5
    amb, inc = sim.ambulances["A0"], sim.incidents["I1"]
    amb.incident_id = inc.id
    sim._ambulance_arrives(amb, inc)
    for p in inc.patients:                                       # only the walking wounded are ready
        if p.status == PatientStatus.READY and p.true_color != Color.GREEN:
            p.status = PatientStatus.TRANSPORTING
    pol._transport(sim)
    assert "Dispatch" not in pol.rt.per_agent and "HospitalCoordination" not in pol.rt.per_agent
    d = pol.decisions[-1]
    nearest = min((c for c in d["candidates"] if c["capability"] >= 1 and c["max_possible_ok"]), key=lambda c: c["eta"])
    assert d["decided_by"] == "nearest (outcome-neutral)" and d["final_destination"] == nearest["hospital_id"]


def test_hospital_report_recovers_when_capacity_frees():
    sim = _sim()
    pol = MultiAgentPolicy(backend="mock")
    pol.bus = __import__("ers.messaging.schema", fromlist=["MessageBus"]).MessageBus(sim)
    pol._refresh_reports(sim)
    before = pol.reports["H1"]["accept"]["red"]
    p = Patient("X", "I1", 40, "adult_trauma", None, False, Color.YELLOW)   # a small change: no new report
    p.true_color = Color.YELLOW
    sim.board.admit("H1", p, Color.YELLOW, 0)
    sim.t = 1
    pol._refresh_reports(sim)
    assert pol.reports["H1"]["accept"]["red"] == before - 1
    sim.board.release("H1", p, Color.YELLOW)
    sim.t = 2
    pol._refresh_reports(sim)                                    # same report (within its TTL), limit back up
    assert pol.reports["H1"]["t"] == 0 and pol.reports["H1"]["accept"]["red"] == before


def test_empty_ambulance_on_the_way_to_a_minor_call_can_go_to_a_starving_one():
    sc = make_scenario()
    rng = __import__("numpy").random.default_rng(0)
    fall = Patient("P20", "I3", 80, "adult_trauma", vitals_for(Color.GREEN, rng), False, Color.GREEN)
    sc.incidents.append(Incident("I3", 0, (16.0, 18.0), "fall", [fall], 1, "A", reported_colors={"green": 1}))
    sim = _sim(sc)
    pol = MultiAgentPolicy(backend="mock")
    sim.t = 5
    assert sim.cad.apply(AssignUnits("I1", ["A0", "A1", "A2", "A3"])).ok   # all needed at the crash: none spare
    assert sim.cad.apply(AssignUnits("I3", ["A4"])).ok
    for iid, prio in (("I2", 1), ("I1", 2), ("I3", 3)):
        sim.incidents[iid].priority = prio
    waiting = {w["amb"].id: w["why"] for w in pol._waiting_units(sim)}
    assert waiting == {"A4": "en_route_to_less_urgent"}
    task = pol._unit_task(sim)
    rows = {r["id"]: r for r in task["incidents"]}
    assert rows["I2"]["starving"]
    assert [c["unit_id"] for c in rows["I2"]["ambulance_candidates"] if c.get("reassignable")] == ["A4"]
    # a plan that leaves the starving cardiac arrest without a unit is flagged for review
    assert pol._unit_issues(task, [])
    plan = pol._valid_assignments(sim, [__import__("ers.agents.schemas", fromlist=["UnitAssignment"]).UnitAssignment(
        incident_id="I2", ambulance_ids=["A4", "A0"], team_ids=[], reason="")], task)
    assert plan == [("I2", ["A4"], [], "")]                      # A0 is not a candidate for I2


def test_yellow_patients_leave_trauma_surgeons_free():
    from ers.env.staff import HospitalBoard
    board = HospitalBoard()
    skill = {s.id: s.skill for s in board.staff}
    ys = []
    for k in range(2):
        y = Patient(f"Y{k}", "I1", 40, "adult_trauma", None, False, Color.YELLOW)
        board.admit("H1", y, Color.YELLOW, 0)
        ys.append(y)
    assert [skill[y.held_doctor_id] for y in ys] == ["emergency", "emergency"]
    assert ys[0].held_doctor_id == ys[1].held_doctor_id          # best fit: the same partly busy doctor
    r = Patient("R1", "I1", 40, "adult_trauma", None, False, Color.RED)
    board.admit("H1", r, Color.RED, 0)
    assert skill[r.held_doctor_id] == "trauma"
