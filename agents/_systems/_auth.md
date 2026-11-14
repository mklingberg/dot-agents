# Secrets from the keychain

Shared by every `_systems/<system>/config.md`. System configs name only their keychain items and env vars; the mechanism is here.

- Secrets live in the login keychain. A login publisher (`~/.config/secrets/environment-secrets.sh`) exports them as env vars via `launchctl setenv`, which only reaches processes started **after** it ran. An app that started first (Orca.app routinely does, and stays up for days) has empty vars.
- **Empty var → refill from the keychain**, do not report missing credentials:

```bash
. ~/.config/secrets/secret-env.sh && secret_env VAR_ONE VAR_TWO
```

  `secret_env` is idempotent and leaves already-set values alone.
- **Every bash call is a fresh shell**: put the `secret_env` line at the start of each call that needs a secret, not once per session.
- Only if the var is still empty after `secret_env` is the keychain item missing: `~/.config/secrets/register-secret.sh <keychain-item>`, then `launchctl kickstart -k gui/$(id -u)/$(launchctl list | awk '/environment-secrets/{print $3}')`.
- Never echo, log or paste a secret; reference `$VAR`. Tokens can contain shell-significant characters — pasting a literal both leaks and corrupts it, so a 401/403 usually means a mangled request, not missing access.
- Keep credential headers/args in arrays (`AUTH=(-H "Authorization: $TOKEN")`) and expand as `"${AUTH[@]}"`; zsh does not word-split a plain string.
