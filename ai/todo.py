# ---------- Knowledge base: IF-THEN rules ----------
# Each rule = (name, [IF facts], THEN fact)
rules = [
    ("R1", ["rain"], "carry_umbrella"),
    ("R2", ["rain", "low_road"], "waterlogged"),
    ("R3", ["waterlogged"], "avoid_rickshaw"),
    ("R4", ["avoid_rickshaw", "metro_open"], "take_metro"),
    ("R5", ["sunny", "short_distance"], "walk"),
    ("R6", ["rush_hour", "long_distance"], "leave_early"),
]
# Facts that are actions, in priority order
actions = ["take_metro", "walk", "leave_early", "carry_umbrella"]


# ---------- Apply the rules (top to bottom, once) ----------
#todo 1: understand the apply_rules function
def apply_rules(facts, rules):
    known = set(facts)
    trace = []
    for name, if_part, then_part in rules:
        if then_part not in known and all(f in known for f in if_part):
            known.add(then_part)          # the rule fires
            line = name + ": " + " AND ".join(if_part)
            trace.append(line + " -> " + then_part)
    return known, trace


# ---------- The agent: percepts -> rules -> actions ----------
def agent(percepts, rules, actions):
    known, trace = apply_rules(percepts, rules)
    print("Percepts:", sorted(percepts))
    for line in trace:
        print("   fired", line)
    chosen = [a for a in actions if a in known]
    print("   Actions:", chosen if chosen else "none")
    print()


agent({"rain", "low_road", "metro_open"}, rules, actions)
agent({"sunny", "short_distance"}, rules, actions)
agent({"rain", "rush_hour", "long_distance"}, rules, actions)

# TODO 2: Add at least TWO new rules to the commute agent
#   example: rules.append(("R7", if hot AND sunny, THEN carry_water))
#   example: rules.append(("R8", if fog AND long_distance, THEN leave_early))
#   If the THEN part is a new action, also add it to the actions list.

# TODO 3: Test your new rules with TWO new percept sets
#   example: agent(if hot AND sunny and short_distance, rules, actions)
#   example: agent(if fog AND long_distance, rules, actions)



# TODO 4: Build YOUR OWN agent
#   - at least 5 rules
#   - at least 1 rule must use the THEN fact of another rule (put it BELOW that rule)
#   - test it with 3 percept sets
my_rules = [
]
my_actions = []
# agent({...}, my_rules, my_actions)
