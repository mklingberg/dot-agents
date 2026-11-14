# Backend SDK and DI wiring

How the LaunchDarkly SDK, user context and DI are set up in My Walley. Read when touching DI wiring, `LdContextFactory`, targeting groups or event tracking.

## DI registration

`src/MyWalley.Infrastructure/ServiceCollectionExtensions.cs`, `AddLaunchDarkly()`:

```csharp
services
    .AddSingleton<LaunchDarklyLoggingAdapter>()
    .AddScoped<LdContextFactory>()
    .AddScoped(provider => provider.GetRequiredService<LdContextFactory>().GetLdContext())
    .AddScoped<IFeatureFlagProvider, LaunchDarklyFeatureFlagProvider>()
    .AddSingleton<ILdClient>(provider => new LdClient(cfg));
```

- `ILdClient` singleton; `IFeatureFlagProvider` scoped (per request); `Lazy<Context>` scoped, resolved lazily.

## Context resolution

`LdContextFactory` builds a `Lazy<Context>` per request, automatically — context is never built by hand.

1. **Internal beta group** — the user's registration number, email or customer ID matches an entry in `LaunchDarklyOptions:ContextMap` → named group context (e.g. `"internal-my-walley"`).
2. **Existing group** — MD5-hashed user ID found in Elasticsearch → reuse the group.
3. **New user** — random group 1–N (`LaunchDarklyOptions:CountryGroupSize`), saved to Elasticsearch.
4. **Fallback** — no user context → `Context.New("Default-Default")`.

Group key format: `my-walley-grp{N}-{countrycode}` (e.g. `my-walley-grp42-se`).

## Config

`appsettings.json`:
```json
"LaunchDarkly": { "SdkKey": "<KEY_VAULT>" },
"LaunchDarklyOptions": {
  "CountryGroupSize": 100,
  "CountryNameByCountryCode": { "se": "Sweden", "no": "Norway", "fi": "Finland", "dk": "Denmark" }
}
```

Per environment (`appsettings.UAT.json`):
```json
"LaunchDarklyOptions": {
  "CountryGroupSize": 10,
  "ContextMap": [{
    "Keys": ["1275550", "618480"],
    "Context": { "key": "internal-my-walley", "name": "Internal Beta Group" }
  }]
}
```

`ContextMap.Keys` accepts registration number, email or customer ID string.

## Provider interface

`IFeatureFlagProvider` (`Collector.Common.FeatureFlags`):

```csharp
bool IsFeatureEnabled<T>(bool defaultValue = false) where T : FeatureFlag<bool>, new();     // use this
bool GetBoolFlag<T>(bool defaultValue = false) where T : FeatureFlag<bool>, new();          // legacy: "Default-Default" context
void SubscribeToBoolFlagChange<T>(Action<bool> action) where T : FeatureFlag<bool>, new(); // rare
```

## Event tracking

Custom events (`LdEventTracker`) inject `ILdClient` and `Lazy<Context>` and call `ldClient.Track("event-name", context)`. Analytics/experiments only; flag evaluation never needs `ILdClient`.
