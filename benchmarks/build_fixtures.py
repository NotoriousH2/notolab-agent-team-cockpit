import argparse
import json
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "dashboard"))

from plugin_api import build_conversation

SEED = 20260826
T0 = 1750000000
BOARD = "perf"
MAX_TS = 1780000000  # ~2026-05-28, safely before "current 2026"

ASSIGNEES = ["coco", "nari", "kongyi", "bori", "dori"]

# D2 base counts
D2_TASKS = 200
D2_COMMENTS = 400
D2_RUNS = 250
D2_EVENTS = 5000

# D2 event kind distribution (sums to 5000)
D2_KINDS = {
    "heartbeat": 3500,
    "commented": 400,
    "created": 200,
    "claimed": 200,
    "spawned": 200,
    "completed": 250,
    "review_requested": 40,
    "changes_requested": 20,
    "scheduled": 20,
    "timed_out": 20,
    "crashed": 10,
    "gave_up": 10,
    "archived": 10,
    "blocked": 60,
    "unblocked": 50,
    "reclaimed": 10,
}

# D2 task status distribution (sums to 200)
D2_STATUSES = {
    "triage": 10,
    "todo": 20,
    "scheduled": 10,
    "ready": 30,
    "running": 30,
    "blocked": 30,
    "review": 30,
    "done": 30,
    "archived": 10,
}

# Scale factors: D1=0.1, D2=1, D3=10
# We use explicit integer counts to avoid float issues.
SCALES = {
    "d1": {
        "tasks": 20,
        "comments": 40,
        "runs": 25,
        "events": 500,
        "kind_scale": 0.1,
        "status_scale": 0.1,
    },
    "d2": {
        "tasks": 200,
        "comments": 400,
        "runs": 250,
        "events": 5000,
        "kind_scale": 1.0,
        "status_scale": 1.0,
    },
    "d3": {
        "tasks": 2000,
        "comments": 4000,
        "runs": 2500,
        "events": 50000,
        "kind_scale": 10.0,
        "status_scale": 10.0,
    },
}


def get_counts(scale_key):
    s = SCALES[scale_key]
    tasks = s["tasks"]
    comments = s["comments"]
    runs = s["runs"]
    events = s["events"]
    
    # Calculate exact kind counts
    kind_counts = {}
    for kind, base in D2_KINDS.items():
        count = int(base * s["kind_scale"])
        kind_counts[kind] = count
        
    # Calculate exact status counts
    status_counts = {}
    for status, base in D2_STATUSES.items():
        count = int(base * s["status_scale"])
        status_counts[status] = count
        
    return tasks, comments, runs, events, kind_counts, status_counts


def generate_text(rng, min_len, max_len):
    length = rng.randint(min_len, max_len)
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
    return "".join(rng.choice(chars) for _ in range(length))


def generate_metadata(rng):
    tests_run = rng.randint(1, 1000)
    changed_files = rng.randint(1, 50)
    commit = "".join(rng.choice("0123456789abcdef") for _ in range(40))
    # Omit commit exactly 30 percent of the time
    if rng.random() < 0.3:
        commit = None
    return {
        "tests_run": tests_run,
        "changed_files": changed_files,
        "commit": commit,
    }


def build_dataset(scale_key, out_dir):
    tasks_count, comments_count, runs_count, events_count, kind_counts, status_counts = get_counts(scale_key)
    
    rng = random.Random(SEED + (1 if scale_key == "d1" else 2 if scale_key == "d2" else 3))
    
    # 1. Generate Tasks
    tasks = {}
    # Determine status for each task
    status_list = []
    for status, count in status_counts.items():
        status_list.extend([status] * count)
    rng.shuffle(status_list)
    
    for i in range(tasks_count):
        task_id = f"t_p{i+1:04d}"
        title = generate_text(rng, 20, 80)
        assignee = ASSIGNEES[i % len(ASSIGNEES)]
        status = status_list[i]
        tasks[task_id] = {
            "id": task_id,
            "title": title,
            "assignee": assignee,
            "status": status,
        }
        
    task_ids = list(tasks.keys())
    
    # 2. Generate Runs
    runs = []
    # Outcome events: completed, timed_out, crashed, gave_up, reclaimed
    # We need to associate runs with outcome events.
    # Let's generate runs first, then map them to events.
    
    # Determine run outcomes based on kind counts for outcome events
    # completed, timed_out, crashed, gave_up, reclaimed are the outcome kinds.
    # Note: 'spawned' is also a run-related event but not an outcome.
    # The prompt says: "Associate up to min(run count, outcome-event count) run IDs for outcome events."
    
    outcome_kinds = ["completed", "timed_out", "crashed", "gave_up", "reclaimed"]
    outcome_event_counts = {k: kind_counts[k] for k in outcome_kinds}
    
    # We have runs_count runs.
    # We need to assign outcomes to runs.
    # Let's create a list of outcomes for the runs.
    # The number of runs is fixed. The number of outcome events is fixed.
    # We will assign outcomes to runs such that the counts match the event counts where possible.
    # Actually, the prompt says "Associate up to min(run count, outcome-event count) run IDs for outcome events."
    # This implies that for each outcome event, we pick a run.
    # But runs also have a status/outcome field.
    
    # Let's generate runs with deterministic outcomes.
    # We'll create a pool of outcomes based on the event counts.
    # If runs_count > sum(outcome_event_counts), some runs might not have a corresponding outcome event?
    # Or maybe runs are generated to match?
    # D2: runs=250. Outcome events: completed(250) + timed_out(20) + crashed(10) + gave_up(10) + reclaimed(10) = 300.
    # So there are more outcome events than runs?
    # "Associate up to min(run count, outcome-event count) run IDs for outcome events."
    # This suggests we pick runs for the events.
    
    # Let's just generate runs with random outcomes first, then when generating events, we pick runs.
    # But run status/outcome must be consistent?
    # "run outcome must use actual values... completed successful runs use outcome='completed', status='done'."
    
    # Let's generate runs.
    for i in range(runs_count):
        run_id = i + 1  # Integer ID
        task_id = task_ids[i % len(task_ids)]
        
        # Determine outcome
        # We need to ensure we have enough of each outcome to satisfy event counts?
        # No, the events are generated separately. The runs just need to exist.
        # But the prompt says "run outcome must use actual values".
        # Let's assign outcomes to runs based on the distribution of outcome events?
        # Or just random?
        # "deterministic with random.Random(SEED + scale)"
        
        # Let's pick an outcome for the run.
        # To be safe, let's make the run outcomes match the event counts as closely as possible?
        # Actually, the events are the source of truth for the timeline.
        # Let's just assign random outcomes to runs for now, ensuring they are valid.
        # But wait, if a run is 'completed', it should have a 'completed' event?
        # The prompt says "Associate up to min(run count, outcome-event count) run IDs for outcome events."
        # This implies we iterate over outcome events and assign them to runs.
        
        # Let's generate runs with placeholder outcomes, then refine?
        # Or better: Generate the list of outcome events first, assign them to runs, then set run outcomes.
        
        # Let's do this:
        # 1. Create list of outcome events (kind, count).
        # 2. Shuffle them.
        # 3. Assign them to runs (cycling through runs if events > runs, or leaving some runs without outcome events if runs > events).
        # 4. Set run outcome based on assigned event.
        # 5. If a run has no assigned outcome event, give it a default (e.g., 'completed' or 'running'?).
        #    But runs must have an outcome.
        #    Let's assume runs are created to match the events?
        #    D2: 250 runs, 300 outcome events.
        #    So some runs will have multiple outcome events? Or some events point to same run?
        #    "Associate up to min(run count, outcome-event count) run IDs for outcome events."
        #    This implies we pick a run for each event.
        
        # Let's generate runs with status 'running' initially.
        runs.append({
            "id": run_id,
            "task_id": task_id,
            "profile": "default",
            "status": "running",
            "outcome": None,
            "summary": generate_text(rng, 0, 2000),
            "metadata": json.dumps(generate_metadata(rng), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
            "error": None,
            "started_at": None,
            "ended_at": None,
        })
        
    # Now, let's assign outcome events to runs.
    # Create a list of (kind, run_id) pairs.
    outcome_events_to_assign = []
    for kind in outcome_kinds:
        for _ in range(kind_counts[kind]):
            outcome_events_to_assign.append(kind)
            
    rng.shuffle(outcome_events_to_assign)
    
    # Assign to runs
    # We have runs_count runs.
    # We have len(outcome_events_to_assign) events.
    # We will assign events to runs in order.
    # If events > runs, some runs get multiple.
    # If runs > events, some runs get none.
    
    run_outcomes = [None] * runs_count
    for i, kind in enumerate(outcome_events_to_assign):
        run_idx = i % runs_count
        run_outcomes[run_idx] = kind
        
    # Set run outcomes
    for i, run in enumerate(runs):
        outcome = run_outcomes[i]
        if outcome is None:
            # Default outcome if no event assigned
            outcome = "completed"
            run["status"] = "done"
            run["outcome"] = "completed"
        else:
            run["outcome"] = outcome
            if outcome == "completed":
                run["status"] = "done"
            elif outcome == "timed_out":
                run["status"] = "timed_out"
            elif outcome == "crashed":
                run["status"] = "crashed"
            elif outcome == "gave_up":
                run["status"] = "gave_up"
            elif outcome == "reclaimed":
                run["status"] = "reclaimed"
            else:
                run["status"] = "failed"
                
        # Set timestamps
        # started_at and ended_at must be monotonic and within bounds.
        # We will assign timestamps later when we assign global event timestamps?
        # No, runs have their own timestamps.
        # Let's assign them now, ensuring they are valid.
        # We need to ensure run timestamps are consistent with event timestamps?
        # The prompt says "timestamps monotonically increasing from t0".
        # It doesn't explicitly say run timestamps must align with event timestamps, but it's good practice.
        # However, events are generated separately.
        # Let's assign run timestamps in a separate pass or now?
        # Let's assign them now, using a portion of the time range.
        
        # Actually, let's generate all events first, then assign timestamps to everything?
        # No, runs are separate objects.
        # Let's assign run timestamps now, ensuring they are within [T0, MAX_TS].
        # We'll use a simple linear distribution for runs.
        
        # But we need to ensure run.ended_at >= run.started_at.
        
        # Let's hold off on run timestamps until we have a global timeline?
        # Or just assign them independently?
        # "run ended_at>=started_at"
        # Let's assign them now.
        
        # We'll use a random start time for each run, and a duration.
        # To keep it simple and deterministic:
        start_offset = rng.randint(0, MAX_TS - T0 - 100)
        duration = rng.randint(10, 1000)
        run["started_at"] = T0 + start_offset
        run["ended_at"] = T0 + start_offset + duration
        
    # 3. Generate Comments
    comments = []
    for i in range(comments_count):
        comment_id = i + 1  # Integer ID
        task_id = task_ids[i % len(task_ids)]
        author = ASSIGNEES[i % len(ASSIGNEES)]
        body = generate_text(rng, 50, 500)
        # Ensure some comments have specific tags?
        # "comments must themselves contain [PLAN]/[DECISION]/evidence text"
        # Let's add these to some comments.
        if i % 10 == 0:
            body = "[PLAN] " + body
        elif i % 10 == 1:
            body = "[DECISION] " + body
        elif i % 10 == 2:
            body = "evidence:accept https://example.test/accept " + body
            
        comments.append({
            "id": comment_id,
            "task_id": task_id,
            "author": author,
            "body": body,
            "created_at": None, # Assign later
        })
        
    # 4. Generate Events
    # We need to generate events with specific kinds.
    # We already have kind_counts.
    # We need to assign task_id, run_id, payload, created_at.
    
    events = []
    event_id = 0
    
    # Create a list of all events to generate
    # We need to handle 'commented' events specially to avoid duplicating comments?
    # "For `commented` events avoid duplicating comments as candidates per plugin logic."
    # This likely means that if a comment exists, we don't create a 'commented' event for it?
    # Or that the 'commented' event payload should not duplicate the comment body?
    # "commented event payload body is ignored by mapping."
    # So we can just create 'commented' events with a payload that is ignored.
    # But we must ensure the count matches.
    
    # Let's create a list of event kinds.
    all_event_kinds = []
    for kind, count in kind_counts.items():
        all_event_kinds.extend([kind] * count)
        
    rng.shuffle(all_event_kinds)
    
    # Now assign task_id, run_id, payload to each event.
    # For 'commented' events, we can associate them with comments?
    # The prompt says "avoid duplicating comments as candidates".
    # Let's just create the events.
    
    # We need to assign run_ids to outcome events.
    # We already have run_outcomes assigned to runs.
    # We need to map outcome events to runs.
    # Let's create a mapping of outcome kind to list of run_ids.
    
    # Re-iterate runs to build mapping
    run_ids_by_outcome = {k: [] for k in outcome_kinds}
    for i, run in enumerate(runs):
        outcome = run["outcome"]
        if outcome in run_ids_by_outcome:
            run_ids_by_outcome[outcome].append(run["id"])
            
    # Now generate events. Counters are dataset-local so generating one
    # dataset alone is byte-identical to generating it after another dataset.
    run_counters = {k: 0 for k in outcome_kinds}
    for kind in all_event_kinds:
        event_id += 1
        task_id = task_ids[event_id % len(task_ids)]
        
        # Determine run_id
        run_id = None
        if kind in outcome_kinds:
            # Pick a run with this outcome
            if run_ids_by_outcome[kind]:
                # Pick deterministically
                # We need to cycle through the runs with this outcome
                # Let's keep a counter for each outcome kind
                idx = run_counters[kind]
                run_id = run_ids_by_outcome[kind][idx % len(run_ids_by_outcome[kind])]
                run_counters[kind] += 1
            else:
                # No run with this outcome? Pick any run
                run_id = runs[event_id % len(runs)]["id"]
                
        elif kind in ["spawned", "claimed", "scheduled", "blocked", "unblocked", "review_requested", "changes_requested", "archived"]:
            # These might also have run_ids?
            # "claimed review provenance may be included deterministically."
            # "claimed review payload uses source_status='review' and event.run_id matching integer run id."
            # So 'claimed' events might have run_id.
            # Let's assign run_id to 'claimed' events if kind is 'claimed' and status is 'review'?
            # No, let's just assign a random run_id for these if needed.
            # The prompt says "Associate up to min(run count, outcome-event count) run IDs for outcome events."
            # It doesn't explicitly say other events have run_ids.
            # But 'claimed' with review provenance needs run_id.
            # Let's assign run_id to 'claimed' events.
            if kind == "claimed":
                run_id = runs[event_id % len(runs)]["id"]
                
        # Payload
        payload = None
        if kind == "commented":
            # Payload body is ignored, but let's put something
            payload = json.dumps({"body": "ignored"}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        elif kind == "claimed":
            # "claimed review payload uses source_status='review'"
            payload = json.dumps({"source_status": "review"}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        elif kind == "heartbeat":
            payload = None
        else:
            payload = None
            
        events.append({
            "id": event_id,
            "task_id": task_id,
            "run_id": run_id,
            "kind": kind,
            "payload": payload,
            "created_at": None, # Assign later
        })
        
    # 5. Assign Timestamps
    # We need to assign created_at to events and comments, and started_at/ended_at to runs.
    # "timestamps monotonically increasing from t0 and never future relative to current 2026"
    # "Generate events in O(N), shuffle deterministic kind list once, then assign monotonic created_at by index."
    
    # Total items to timestamp: events + comments
    # Runs have their own timestamps, but let's ensure they are consistent?
    # The prompt says "run ended_at>=started_at".
    # Let's assign event and comment timestamps first.
    
    total_items = len(events) + len(comments)
    # We have T0 to MAX_TS.
    # Let's distribute them evenly.
    
    # Create a list of (item, type)
    # We need to interleave them? Or just assign sequential times?
    # "assign monotonic created_at by index"
    # Let's just assign sequential times to all events and comments combined.
    
    # But events and comments are separate lists.
    # Let's create a combined list of references.
    
    # Actually, let's just assign times to events and comments separately, but ensure they are within bounds.
    # To be safe, let's assign times to all items in a single pass.
    
    # Create a list of all items that need a timestamp
    # We'll use a list of tuples (item, field)
    
    # But we need to ensure that for a given task, events are in order?
    # The prompt doesn't explicitly require per-task ordering, just global monotonic?
    # "timestamps monotonically increasing from t0"
    # This usually means global monotonic.
    
    # Let's assign global monotonic timestamps.
    
    # We have events_count + comments_count items.
    # Let's create a list of all items.
    
    # To avoid modifying the original lists, we'll just assign times directly.
    
    # Let's calculate the time step.
    # time_step = (MAX_TS - T0) / total_items
    # But we need integer timestamps.
    
    # Let's just assign T0 + i * step
    
    # We need to be careful with runs.
    # Let's assign run timestamps after, ensuring they are within bounds.
    
    # Assign event and comment timestamps
    # We'll interleave them to make it look natural?
    # Or just assign events first, then comments?
    # Let's just assign them in the order they appear in their respective lists.
    # But that might not be monotonic if we don't interleave.
    # Let's create a combined list of indices.
    
    # Actually, the simplest way is to assign times to events and comments such that they are monotonic.
    # Let's just assign times to events first, then comments, but ensure the max time of events < min time of comments?
    # No, that's not necessary.
    # Let's just assign times to all items in a single sequence.
    
    # Create a list of (item, field)
    # We'll use a list of dictionaries.
    
    # Let's just assign times to events and comments separately, but use a global counter.
    
    global_counter = 0
    total_items = len(events) + len(comments)
    step = (MAX_TS - T0) // total_items if total_items > 0 else 0
    
    for event in events:
        event["created_at"] = T0 + global_counter * step
        global_counter += 1
        
    for comment in comments:
        comment["created_at"] = T0 + global_counter * step
        global_counter += 1
        
    # Now assign run timestamps
    # We need to ensure run.ended_at >= run.started_at
    # And they should be within [T0, MAX_TS]
    # Let's assign them now.
    # We'll use a random start time for each run, and a duration.
    # But we need to ensure they are deterministic.
    # We already used rng for other things.
    # Let's use a new rng for run timestamps?
    # Or just use the same rng.
    
    # Let's assign run timestamps using the same rng.
    for run in runs:
        # Pick a start time
        start_offset = rng.randint(0, MAX_TS - T0 - 100)
        duration = rng.randint(10, 1000)
        run["started_at"] = T0 + start_offset
        run["ended_at"] = T0 + start_offset + duration
        
    # 6. Build Fixture
    fixture = {
        "id": scale_key,
        "title_ko": f"Perf Fixture {scale_key}",
        "board": BOARD,
        "seed": SEED,
        "counts": {
            "tasks": tasks_count,
            "comments": comments_count,
            "runs": runs_count,
            "events": events_count,
        },
        "tasks": tasks,
        "events": events,
        "comments": comments,
        "runs": runs,
        "expected_conversation": None, # Fill later
        "created_at_max": MAX_TS,
    }
    
    # 7. Build Conversation
    # tasks_dict is keyed by id
    # events, comments, runs are lists
    conversation = build_conversation(events, comments, runs, tasks)
    fixture["expected_conversation"] = conversation
    
    # 8. Validate
    # Check counts
    assert len(tasks) == tasks_count, f"Task count mismatch: {len(tasks)} != {tasks_count}"
    assert len(comments) == comments_count, f"Comment count mismatch: {len(comments)} != {comments_count}"
    assert len(runs) == runs_count, f"Run count mismatch: {len(runs)} != {runs_count}"
    assert len(events) == events_count, f"Event count mismatch: {len(events)} != {events_count}"
    
    # Check event kind counts
    actual_kind_counts = {}
    for event in events:
        kind = event["kind"]
        actual_kind_counts[kind] = actual_kind_counts.get(kind, 0) + 1
        
    for kind, count in kind_counts.items():
        assert actual_kind_counts.get(kind, 0) == count, f"Kind count mismatch for {kind}: {actual_kind_counts.get(kind, 0)} != {count}"
        
    # Check D3 conversation length
    if scale_key == "d3":
        conv_len = len(conversation)
        assert 49600 <= conv_len <= 52500, f"D3 conversation length out of range: {conv_len}"
        
    # Write to file
    out_path = out_dir / f"perf-{scale_key}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fixture, f, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        f.write("\n")
        
    return out_path, fixture["counts"], len(conversation)


def build_demo(out_dir):
    # Demo lecture: 5 tasks, <=60 events, <=20 comments, exactly 5 runs
    # Includes [PLAN], [DECISION], blocked/unblocked, review_requested, changes_requested, rerun, evidence:accept, done
    # Include expected_conversation and created_at_max
    
    rng = random.Random(SEED + 100)
    
    tasks = {}
    task_ids = []
    for i in range(5):
        task_id = f"t_demo_{i+1}"
        tasks[task_id] = {
            "id": task_id,
            "title": f"Demo Task {i+1}",
            "assignee": ASSIGNEES[i % len(ASSIGNEES)],
            "status": "done",
        }
        task_ids.append(task_id)
        
    runs = []
    for i in range(5):
        run_id = i + 1
        task_id = task_ids[i]
        runs.append({
            "id": run_id,
            "task_id": task_id,
            "profile": "demo",
            "status": "done",
            "outcome": "completed",
            "summary": "Demo run summary",
            "metadata": json.dumps({"tests_run": 1, "changed_files": 1, "commit": "a" * 40}, sort_keys=True, separators=(',', ':'), ensure_ascii=False),
            "error": None,
            "started_at": T0 + i * 100,
            "ended_at": T0 + i * 100 + 50,
        })
        
    comments = []
    # Include specific comments
    comments.append({
        "id": 1,
        "task_id": task_ids[0],
        "author": "coco",
        "body": "evidence:accept https://example.test/accept",
        "created_at": T0 + 10,
    })
    comments.append({
        "id": 2,
        "task_id": task_ids[1],
        "author": "nari",
        "body": "[PLAN] Plan for task 2",
        "created_at": T0 + 20,
    })
    comments.append({
        "id": 3,
        "task_id": task_ids[2],
        "author": "kongyi",
        "body": "[DECISION] Decision for task 3",
        "created_at": T0 + 30,
    })
    
    events = []
    event_id = 0
    
    # Create specific events
    # blocked/unblocked
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[0],
        "run_id": None,
        "kind": "blocked",
        "payload": None,
        "created_at": T0 + 40,
    })
    event_id += 1
    
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[0],
        "run_id": None,
        "kind": "unblocked",
        "payload": None,
        "created_at": T0 + 50,
    })
    event_id += 1
    
    # review_requested
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[1],
        "run_id": 1,
        "kind": "review_requested",
        "payload": None,
        "created_at": T0 + 60,
    })
    event_id += 1
    
    # changes_requested
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[1],
        "run_id": 1,
        "kind": "changes_requested",
        "payload": None,
        "created_at": T0 + 70,
    })
    event_id += 1
    
    # rerun (spawned)
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[1],
        "run_id": 2,
        "kind": "spawned",
        "payload": None,
        "created_at": T0 + 80,
    })
    event_id += 1
    
    # completed/done
    events.append({
        "id": event_id + 1,
        "task_id": task_ids[1],
        "run_id": 2,
        "kind": "completed",
        "payload": None,
        "created_at": T0 + 90,
    })
    event_id += 1
    
    # Add more events to reach <=60
    # We have 6 events. Let's add some heartbeats.
    for i in range(50):
        events.append({
            "id": event_id + 1,
            "task_id": task_ids[i % 5],
            "run_id": None,
            "kind": "heartbeat",
            "payload": None,
            "created_at": T0 + 100 + i,
        })
        event_id += 1
        
    # Ensure counts
    assert len(tasks) == 5
    assert len(events) <= 60
    assert len(comments) <= 20
    assert len(runs) == 5
    
    fixture = {
        "id": "demo-lecture",
        "title_ko": "Demo Lecture",
        "board": BOARD,
        "seed": SEED,
        "counts": {
            "tasks": 5,
            "comments": len(comments),
            "runs": 5,
            "events": len(events),
        },
        "tasks": tasks,
        "events": events,
        "comments": comments,
        "runs": runs,
        "expected_conversation": None,
        "created_at_max": T0 + 150,
    }
    
    conversation = build_conversation(events, comments, runs, tasks)
    fixture["expected_conversation"] = conversation
    
    out_path = out_dir / "demo-lecture.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fixture, f, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        f.write("\n")
        
    return out_path, fixture["counts"], len(conversation)


def main():
    parser = argparse.ArgumentParser(description="Build fixtures")
    parser.add_argument("--datasets", nargs="+", choices=["d1", "d2", "d3"], default=["d1", "d2", "d3"])
    args = parser.parse_args()
    
    out_dir = REPO_ROOT / "dashboard" / "fixtures"
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Always generate demo
    demo_path, demo_counts, demo_conv_len = build_demo(out_dir)
    print(f"Demo: {demo_path}, counts={demo_counts}, conv_len={demo_conv_len}")
    
    # Generate requested datasets
    for dataset in args.datasets:
        path, counts, conv_len = build_dataset(dataset, out_dir)
        print(f"{dataset}: {path}, counts={counts}, conv_len={conv_len}")


if __name__ == "__main__":
    main()