# Backend flags (Teamy C# stack)

Paths below are from My Walley (`MyWalley.*`); other backends follow the same shape — find the flags directory by searching for `: FeatureFlag<bool>` and copy that file's directory and namespace.

## Flag class

One file per flag, one class per file, in the flags directory (My Walley: `Foundation/FeatureFlags/` in the Domain project).

```csharp
using Collector.Common.FeatureFlags;

namespace MyWalley.Domain.Foundation.FeatureFlags; // match existing flag files

public class JIMS5690_Missing_Duedate_From_Mx : FeatureFlag<bool>
{
    public override string Keyname => "teamy-f061bc7f-7d02-4996-b1b9-59b282199e29";
}
```

- Inherits `FeatureFlag<T>` from `Collector.Common.FeatureFlags`; `bool` unless told otherwise.
- Class name = file name = flag name in the service: `JIMS####_Short_Description`.
- `Keyname` = `"teamy-{guid}"`, a freshly generated GUID, never derived from the class name. Older flags used descriptive keys (`teamy-JIMS####_...`); new flags use the GUID form.
- `Keyname` equals the key of the flag created in the service.

## Create

1. Get the Jira ticket number and a PascalCase description (ask if missing).
2. Search for an existing `: FeatureFlag<bool>` class; create the new file next to it with its namespace.
3. Generate the GUID with `uuidgen` (lowercase) and put it in `Keyname`.
4. Hand the service half to Delivery: create the flag (off) with name = class name and key = `Keyname`.

Done when the flag exists in both places and no other flag already carries the ticket number.

## Use

Inject `IFeatureFlagProvider` and evaluate with `IsFeatureEnabled<T>()`.

| Layer | Injection |
|---|---|
| Middleware, query/command handler, service, event handler | constructor |
| Minimal API endpoint | `[FromServices] IFeatureFlagProvider featureFlagProvider` parameter |
| GraphQL extension | `[Service] IFeatureFlagProvider featureFlagProvider` parameter |

```csharp
public class MyQueryHandler(IFeatureFlagProvider featureFlagProvider /* … */)
    : IQueryHandler<MyQuery, MyResult>

if (featureFlagProvider.IsFeatureEnabled<JIMS####_My_Flag>())
{
    // new behaviour
}
else
{
    // old behaviour
}
```

- Default is `false`; pass `true` only when the safe default is "on".
- Add `using MyWalley.Domain.Foundation.FeatureFlags;`.

Done when it builds, the flag class exists, and no `ILdClient` or key string was introduced.

## Anti-patterns

| Pattern | Why it hurts | Instead |
|---|---|---|
| Merging a behaviour change without a flag | merge = live in production, no rollback | wrap in `IsFeatureEnabled<T>()` |
| `ILdClient` / `BoolVariation` in business logic | bypasses the provider, hard to test | `IFeatureFlagProvider.IsFeatureEnabled<T>()` |
| Hardcoded `"teamy-…"` strings | typo-prone, not searchable by class | the typed class |
| `GetBoolFlag<T>()` | legacy; `"Default-Default"` context ignores the real user | `IsFeatureEnabled<T>()` |
| Testing only the flag-on path | the off path is production's default | one test per path |
| Fully rolled-out flag left in code | dead code, unclear what is live | remove (below) |
| `Context.New(...)` / `User.Builder(...)` by hand | skips group assignment in `LdContextFactory` | inject `Lazy<Context>`; only `LdContextFactory` and `LdContextQueryHandler` construct context |

## Test

Tools: FakeItEasy + AutoFixture (`AutoTestData`).

```csharp
[Theory, AutoTestData]
public async Task Returns_new_behaviour_when_flag_enabled(
    [Frozen] IFeatureFlagProvider featureFlagProvider,
    MyHandler sut,
    MyQuery query,
    CancellationToken cancellationToken)
{
    A.CallTo(() => featureFlagProvider.IsFeatureEnabled<JIMS####_My_Flag>(false))
        .Returns(true);

    var result = await sut.Handle(query, cancellationToken);

    result.ShouldBe(/* expected */);
}
```

- `[Frozen]` injects the same mock into `sut`.
- Pass the default (`false`) to match the signature.
- Unmocked `IsFeatureEnabled` returns `false` — a safe default.
- Off path: same test with `.Returns(false)` asserting the old behaviour (e.g. `UserJwtQueryHandlerTests`: `JIMS6015_Enable_Intercom_Chat` off → result empty).

Every flag on for a whole test — `AllFeaturesEnabledCustomization` (My Walley: `test/MyWalley.Domain.Tests/AutoData/Customizations/AllFeaturesEnabledCustomization.cs`):

```csharp
public class AllFeaturesEnabledCustomization : ICustomization
{
    public void Customize(IFixture fixture)
    {
        var featureFlags = fixture.Freeze<IFeatureFlagProvider>();
        A.CallTo(featureFlags)
            .Where(call => call.Method.Name == "IsFeatureEnabled")
            .WithReturnType<bool>()
            .Returns(true);
    }
}

[Theory, AutoTestData(typeof(AllFeaturesEnabledCustomization))]
public async Task Works_with_all_flags_on(...) { ... }
```

Done when: ≥1 test with the flag on, ≥1 with it off, `[Frozen]` used, no real `ILdClient`, tests pass.

## Remove (code half)

Precondition: the flag is on and verified in production, and the user confirms making the behaviour unconditional.

1. Search `src/` and `test/` for the class name `JIMS####_Description`.
2. Per usage, inline the enabled branch and delete the disabled branch; if the flag guarded a whole method/endpoint, drop the guard.
3. If `featureFlagProvider` is now unused in the class, remove the constructor parameter and the `using …FeatureFlags;` (when no other flag remains).
4. Delete the flag class file.
5. Tests: delete disabled-path tests, delete the `A.CallTo(() => …IsFeatureEnabled<JIMS####_…>(…))` setups, drop an unused `[Frozen] IFeatureFlagProvider` parameter.
6. `dotnet build` and `dotnet test`.
7. Service half, after the removal PR merges: Research checks the flag is dead (`lastRequested`), Delivery archives it (archive, delete only when the user said delete).

Done when: no `IsFeatureEnabled<T>()` calls or class file remain, enabled path inline, disabled path gone, build and tests pass.
