# Account and repository transfer checklist

## ChatGPT account

- The Plus subscription belongs to the account that purchased it. Signing into a friend's account does not move your subscription or merge your account history.
- Use the friend's account only with their permission. Do not exchange passwords or authentication codes in chat.
- Chat history, memory and connected-app permissions do not automatically transfer between accounts. This Git handoff is the portable source of project context.
- The new account must connect its own GitHub integration and authorize access to the repository if it wants direct GitHub operations.

## GitHub access

- Repository is public, so anyone can clone and read it.
- Public visibility does not grant push rights.
- The repository owner must add the new GitHub identity as a collaborator with appropriate write access, or the friend should fork the repository and send PRs.
- Confirm the new GitHub connection can read the repo, open PRs and see Actions before relying on it.
- Do not paste personal access tokens or private SSH keys into ChatGPT, issues or the repository.

## Clone and verify

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
git remote -v
git status --short
git log -5 --oneline --decorate
git branch -a
```

Then read:
- `AGENTS.md`
- `docs/HANDOFF/README.md`
- `docs/HANDOFF/PROJECT_STATE.md`
- `docs/HANDOFF/NEXT_STEPS.md`
- `docs/HANDOFF/ASSETS_AND_REFERENCES.md`
- `docs/HANDOFF/AGENTS.md`

## Keep the work safe

Never commit:
- passwords, recovery codes, API keys, GitHub tokens or cookies;
- private keys, seed phrases, wallet signatures or personal addresses;
- raw paid provider response bodies or sensitive receipts;
- hidden Anjoman material or content not explicitly approved for public release.

Do not run any action that signs, uploads, pays, purchases, submits, deploys, transacts or changes signers without the owner's explicit approval for that exact action.

## First-session acceptance test

The new account should be able to state:
1. The current main SHA and current open PRs.
2. The current fixed score and demo threshold.
3. The current official deadline.
4. The exact blocker in PR #184.
5. Why PR #167 and #160 are negative results.
6. Why the 14-row generated Anjoman packet is not eligible.
7. The next command or code path it will inspect, without creating duplicate work.
