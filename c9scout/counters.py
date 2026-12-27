"""Plain-language counter ideas for a repeated utility spot or Operator angle.

These are rules of thumb written for coaches, not model output: each one is tied to the
pattern it answers so the coach can judge it.
"""

from __future__ import annotations

COUNTERS = {
    "Cypher trapwire": "Send recon (Sova dart, Fade prowler, KAY/O knife) or a Raze bot through {spot} before the entry, or break the wire from range on contact.",
    "Cypher camera": "Expect info at {spot}: shoot the camera on sight, and fake through it to pull rotations.",
    "Cypher cage": "The cage at {spot} is a one-way smoke: don't swing through it; wait it out or flash past it.",
    "Killjoy alarmbot": "Clear the alarmbot at {spot} with utility (Raze paint shells, Breach stun) before pushing past it.",
    "Killjoy turret": "Expect the turret at {spot} to call your push: break it early from long range.",
    "Killjoy nanoswarm": "Nanoswarms at {spot} punish post-plant spots there: plant for an alternate position.",
    "Chamber trip": "The trip at {spot} slows the first player through: send recon or shoot it before entering.",
    "Chamber teleport": "The teleport anchor near {spot} means Chamber can take a shot and leave: trade fast or cut the anchor first.",
    "Deadlock sensor": "Walk (don't run) near the sensor at {spot}, or break it before executing.",
    "Deadlock wall": "Hold off committing into the barrier at {spot} until it breaks; play for the retake.",
    "Vyse wall": "Expect the wall at {spot} to cut your team in half: hit with everyone on one side of it, or break it first.",
    "Vyse razorvine": "Razorvine at {spot} slows a rush: clear it with a damaging ability or plant elsewhere.",
    "Veto chokehold": "Chokehold at {spot} holds entries: recon it first and break it before swinging.",
    "Veto crosscut": "Expect a teleport play from {spot}: keep a player watching that angle.",
    "Viper wall": "Viper's wall is set the same way at {spot}: plan smokes and the entry around that line, and punish the lineup.",
    "Viper orb": "The orb at {spot} is used to deny the site: bring a way to clear or force it early.",
    "Brimstone beacon": "A stim at {spot} means a fast hit from there: stack utility to stall that entry.",
}


def counter_for(label: str, spot: str) -> str:
    text = COUNTERS.get(label)
    if text:
        return text.format(spot=spot or "that spot")
    return f"Plan for {label} at {spot or 'that spot'}: send recon or utility there before committing."


def operator_counter(player: str, spot: str, rate: float) -> str:
    return (
        f"{player} sets up at {spot} with the Operator in {rate:.0%} of rounds: smoke or flash {spot} "
        "before swinging it, or open with a different entry and punish the rotation."
    )
