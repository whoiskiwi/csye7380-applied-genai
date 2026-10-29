# Talk script: Negotiation Experiment Brief

About 8 minutes. Each part matches a section of the short report.

## Opening (conclusion boxes)

Imagine a pile-up on the freeway at rush hour. Eight people are hurt, two are trapped in their cars. At the same time, across town, someone collapses with a cardiac arrest. The city has six ambulances, and three hospitals that are good at different things. Someone has to decide which call gets an ambulance first, and which hospital each patient goes to.

In real life these decisions are made by different people with different priorities. Our project asks a simple question: if we let AI agents play these roles and negotiate with each other, does the emergency response actually get better?

I'll give you the answer up front, and then explain how we got there. Yes, negotiation helps, but not in the way we first thought. It does not help much with choosing the right hospital. What it does, reliably, is get an ambulance to the most urgent calls, like cardiac arrest and stroke, about ten minutes sooner.

## 1. Workflow

Here is how the system works. A call comes in, and a call-taker, which is simulated by code, writes down what the caller says. The Incident Assessment agent looks at all open incidents and ranks them by urgency. The Dispatch agent sends ambulances in that order.

When patients are loaded into an ambulance, Dispatch proposes a hospital. The Hospital Coordination agent can accept that proposal, reject it, or counter with a different hospital. They can go back and forth up to three rounds. If they still disagree, or if two incidents want the same ambulance, the commander agent makes the final call.

One design rule matters a lot: agents only propose. A piece of plain code, the dispatch system, checks every decision before it happens. An ambulance can't be sent to two places, and a hospital can't take more patients than it has beds for. So even when a model makes a mistake, the simulation stays realistic.

## 2. Models and environment

We built all the agents with the OpenAI Agents SDK, as the assignment requires. To keep the cost at zero while developing, we ran free open-source models, Alibaba's Qwen 2.5, through a tool called Ollama. Ollama speaks the same API as OpenAI, so our code doesn't change at all. Switching to GPT models is one line in a config file.

We gave the larger 14-billion-parameter model to the two roles that make the hardest trade-offs, Hospital Coordination and the commander. The other agents use the smaller 3-billion-parameter model. Everything ran on a V100 GPU on the university's Explorer cluster. Every model answer is cached, so anyone can replay our runs and get exactly the same results without a GPU.

## 3. How we test whether negotiation helps

If we just compared our agents against simple rules and the agents won, we couldn't tell whether negotiation was the reason. So we ran the same agents twice: once with negotiation, which we call MA, and once with negotiation switched off, which we call MA-NoNeg. Same models, same prompts, same incidents. Only negotiation differs. Any difference between them comes from negotiation.

We also included two rule-based methods as reference points: B0 sends patients to the nearest hospital, and B1 follows standard field-triage rules.

We tested three scenarios: the freeway pile-up, a food-poisoning outbreak at a banquet, and both happening at once. Because every method faces exactly the same incidents, we can compare them in pairs and use proper statistics.

## 4. Four experiments

We didn't get the answer in one try. We ran four experiments, and each one taught us something.

In round one, negotiation looked great. In the freeway scenario, the version with negotiation served 74 percent of patients in time, versus 46 percent without it. But in the food-poisoning scenario it was actually worse, and that didn't make sense. So we read the decision logs and found bugs. For example, the hospital agent would say "accept" but name a different hospital, and our code quietly used that hospital, sending a patient twice as far away. These bugs hurt the version without negotiation more, which made negotiation look better than it was. We fixed them.

In round two, with the bugs fixed, the difference disappeared. So we asked why, and found two things. First, choosing a hospital had almost no room for improvement. By the time a critical patient was loaded into an ambulance, there usually was no specialist hospital close enough to reach in time anyway. The real bottleneck was ambulances, not hospitals. Second, one of our own fixes from round one was wrong. We had banned the commander from moving an ambulance that was waiting for trapped patients. But those trapped patients couldn't be saved in time either way, while that ambulance could have reached a cardiac-arrest patient. With the ban, three cardiac-arrest patients left the scene 45 to 65 minutes later and missed their time window.

In round three, we let the commander move a waiting ambulance, but only to a more urgent call, and only when the trapped patient would take more than fifteen minutes to free. Now negotiation showed a significant improvement in patients served in time.

But we were careful here. We had tuned the system on the same incidents we were testing. So in the fourth experiment, we ran exactly the same code on five new sets of incidents we had never looked at.

## 5. The four comparisons

This chart is the key result. Each row is one experiment. The dot shows how much better negotiation did, and the line shows how sure we are. If the line doesn't cross zero, the result is significant, and it's orange.

On the left, patients served in time: only round three is orange. On the new data, the gain disappears. So we don't claim it.

On the right, response time to cardiac arrest and stroke: negotiation gets there faster in round two, round three, and on the new data, where the gain is even larger, about thirteen and a half minutes. Combining both sets, thirty pairs, it is 10.6 minutes faster, with a p-value below 0.001. This is our most reliable finding.

## 6. Change on the same incidents

These two charts follow the same incidents across the first three rounds. You can see the version without negotiation jump up in round two, when the bugs were fixed, and the version with negotiation pull ahead in round three, when the commander was allowed to move ambulances. The fourth experiment used different incidents, so it isn't on these charts.

## 7. Agents versus the rule baseline

Compared with the standard triage rules, our agents send many more patients to a hospital with the right specialty, about 11.5 percentage points more, while serving about the same share of patients in time.

## 8. Conclusion

So, to answer our question: negotiation between agents does make a measurable difference, but in a specific place. It helps give scarce ambulances to the most urgent patients first. It does little for choosing hospitals, because in these scenarios the shortage is ambulances.

We also learned three lessons about doing experiments like this. First, look for the cause before trusting a result; our first exciting result was caused by bugs. Second, judge decisions by outcomes, whether patients were actually helped, not by a measure that only looks reasonable. And third, confirm results on data you didn't tune on; one of our results disappeared when we did.

Thank you.
