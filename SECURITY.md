# Security Policy

## Supported versions

Only the latest version of this project is supported.

If you’re running an older version, please update before reporting issues.

---

## Reporting a security issue

If you discover a security issue, please **do not open a public issue**.

Instead:
- Open a GitHub Security Advisory  
  or
- Contact the maintainer privately (if contact info is available)

This helps prevent accidental exposure while the issue is being fixed.

---

## Security notes

- Keep the S3 bucket private and block public object access
- Treat temporary presigned URLs as credentials until they expire
- Keep S3 secret keys and Telegram session files private
- Bot access can be restricted using an allowlist
- An unset or empty `ALLOWED_USERS` lets anyone submit files in a private chat, subject to the configured quotas

---

## Responsibility

You are responsible for:
- Protecting your credentials
- Controlling who can use your bot
- Running the bot in an environment you trust

This project is provided as-is and is intended for **private file upload and backup use cases**.
