using System.Collections.Generic;
using Xunit;

/// The wire format: every kind of field written and read back, with reflection-based JSON off
/// (as in the web build; see the project file).
public sealed class NetMessageTests
{
    [Fact]
    public void AMessageRoundTripsWithEveryKindOfField()
    {
        NetMessage sent = new NetMessage
        {
            Type = "draft", Name = "Robin", VsAi = true, Step = 3, Kind = "pick", Card = "Pip",
            Picks = [["Pip", "Fennel"], ["Bat"]], Bans = [null, "Pip"], Seed = ulong.MaxValue,
            Units = [new NetUnit(0, 1, "Pip")], Seconds = 12.5f, Fingerprint = 42,
            Profile = new NetProfile("id", "Robin", 3, 1, "secret"), Team = ["Pip"],
        };

        NetMessage? back = NetMessage.Parse(sent.ToBytes());

        Assert.NotNull(back);
        Assert.Equal("draft", back.Type);
        Assert.Equal("Robin", back.Name);
        Assert.True(back.VsAi);
        Assert.Equal(3, back.Step);
        Assert.Equal("pick", back.Kind);
        Assert.Equal("Pip", back.Card);
        Assert.Equal(new List<string> { "Pip", "Fennel" }, back.Picks![0]);
        Assert.Equal(new List<string?> { null, "Pip" }, back.Bans);
        Assert.Equal(ulong.MaxValue, back.Seed);
        Assert.Equal(new NetUnit(0, 1, "Pip"), back.Units![0]);
        Assert.Equal(12.5f, back.Seconds);
        Assert.Equal(42UL, back.Fingerprint);
        Assert.Equal(new NetProfile("id", "Robin", 3, 1, "secret"), back.Profile);
    }

    [Fact]
    public void TheWireNamesAreCamelCaseAndDefaultsAreLeftOut()
    {
        string json = System.Text.Encoding.UTF8.GetString(new NetMessage { Type = "join", ProfileId = "x" }.ToBytes());
        Assert.Equal("{\"type\":\"join\",\"profileId\":\"x\"}", json);
    }

    [Fact]
    public void NotAMessageParsesAsNull()
    {
        Assert.Null(NetMessage.Parse("not json"u8));
        Assert.Null(NetMessage.Parse("{}"u8));
    }
}
