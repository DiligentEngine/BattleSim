using System.Collections.Generic;

/// A turn's decision, whoever made it (the player's HUD, the AI, Auto, later a remote player): the
/// acting unit, its skill by index, and the unit the skill is aimed at (itself for a skill on its
/// user). Battle.Check says whether it may be played now.
public readonly record struct TurnCommand(int Actor, int Skill, int Target);

/// What the battle decided, in order, for the game to show (and, later, for a server to send):
/// a client only plays these, it works nothing out.
public abstract record BattleEvent;

/// `Actor`'s turn begins (its effects already counted down: EffectDropped before this).
public sealed record TurnStarted(int Actor) : BattleEvent;

/// `Actor` uses skill `Skill` aimed at `Target`, its actions reaching `Targets` (each unit once).
public sealed record SkillUsed(int Actor, int Skill, int Target, IReadOnlyList<int> Targets) : BattleEvent;

public sealed record Damaged(int Unit, int Amount, int HpAfter, bool Crit = false) : BattleEvent;

public sealed record Healed(int Unit, int Amount, int HpAfter) : BattleEvent;

public sealed record EffectApplied(int Unit, StatusEffect Effect) : BattleEvent;

public sealed record EffectDropped(int Unit, StatusEffect Effect) : BattleEvent;

public sealed record Died(int Unit) : BattleEvent;

/// `Unit`'s turn bar filled by `Amount` (hastened), to `BarAfter`.
/// A stunned unit's turn came and passed: it did nothing (its bar emptied, its effects counted down).
public sealed record TurnSkipped(int Unit) : BattleEvent;

public sealed record TurnBarRaised(int Unit, int Amount, int BarAfter) : BattleEvent;

/// The battle is over: `Winner` the side left standing.
public sealed record BattleOver(int Winner) : BattleEvent;
