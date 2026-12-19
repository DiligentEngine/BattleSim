using System.Linq;
using Xunit;

/// Thistle's rules: while it taunts, its enemies' single-target skills can be aimed only at it
/// (the AI's too); skills on every enemy are not held.
public class ThistleTests
{
    // Pip (0) against Thistle (1) and the Bat (2): Thistle curls up on its first turn, the Bat
    // swoops Pip, Pip swoops the Bat until Thistle has curled; then it is Pip's turn.
    private static Battle UntilPipFacesTaunt()
    {
        Battle b = new Battle([(0, 0, Card.Pip), (1, 0, Card.Thistle), (1, 1, Card.Bat)], 1);
        for (int guard = 0; guard < 20; guard++)
        {
            b.BeginTurn();
            if ((b.Actor == 0) && b.Unit(1).Taunts)
            {
                return b;
            }

            b.Apply(b.Actor switch
            {
                0 => new TurnCommand(0, 0, 2),
                1 => new TurnCommand(1, b.Unit(1).IsReady(1) ? 1 : 0, b.Unit(1).IsReady(1) ? 1 : 0),
                _ => new TurnCommand(2, 0, 0),
            });
        }

        throw new System.InvalidOperationException("Thistle never taunted on Pip's turn");
    }

    [Fact]
    public void SingleTargetSkillsMustAimAtTheTaunter()
    {
        Battle b = UntilPipFacesTaunt();
        Assert.NotNull(b.Check(new TurnCommand(0, 0, 2)));      // Slash at the Bat: no
        Assert.Null(b.Check(new TurnCommand(0, 0, 1)));         // Slash at Thistle
        Assert.True(b.Unit(1).Has("curled"));
    }

    [Fact]
    public void SkillsOnEveryEnemyAreNotHeld()
    {
        Battle b = UntilPipFacesTaunt();
        Skill pollen = Card.Fennel.Skills[2];                    // on every enemy
        Assert.Equal(SkillTarget.AllEnemies, pollen.Target);
        Assert.True(b.CanAim(b.Unit(0), pollen, b.Unit(2)));
    }

    [Fact]
    public void TheAiAimsAtTheTaunter()
    {
        for (ulong seed = 1; seed <= 20; seed++)
        {
            Battle b = UntilPipFacesTaunt();
            TurnCommand c = BattleAi.Choose(b, new BattleRng(seed));
            if (Card.Pip.Skills[c.Skill].Target == SkillTarget.SingleEnemy)
            {
                Assert.Equal(1, c.Target);
            }
        }
    }
}
