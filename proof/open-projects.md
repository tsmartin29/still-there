# still-there on two open projects

December 22, 2026, each manual against the words of the app at the same commit.

```
# Zulip, commit 1759994e4
python3 still_there.py starlight_help/src/content --words web/templates --words web/src --words templates/zerver --since "1 year ago"

# Immich, commit 465f60135
python3 still_there.py docs/docs --words i18n/en.json
```

This is the second measurement. After the first one the tool was repaired, because it had missed renamed words in small test projects. The verdicts were made by an AI agent, Claude, that looked up every one in the manual, in the app and in the commit.

| | Where | Quoted | What the tool says | Verdict | Why |
|---|---|---|---|---|---|
| Zulip | [configure-who-can-invite-to-channels.mdx:56](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/configure-who-can-invite-to-channels.mdx?plain=1#L56) | Subscription permissions | is now "Subscription management", [be4da6c8d](https://github.com/zulip/zulip/commit/be4da6c8d), July 17, 2026 | **right** | The section was renamed. Other help pages already use the new name. |
| Zulip | [export-your-organization.mdx:26](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/export-your-organization.mdx?plain=1#L26) | Public data only | is gone, [7f6b7d22b](https://github.com/zulip/zulip/commit/7f6b7d22b), January 15, 2026 | **right** | The choice now says "Public data". |
| Zulip | [direct-messages.mdx:47](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/direct-messages.mdx?plain=1#L47) | back to channels | is gone, [161a43073](https://github.com/zulip/zulip/commit/161a43073), March 6, 2026 | **right** | The link now says "Back". |
| Zulip | [left-sidebar.mdx:133](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/left-sidebar.mdx?plain=1#L133) | back to channels | the same | **right** | The same. |
| Zulip | [left-sidebar.mdx:150](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/left-sidebar.mdx?plain=1#L150) | back to channels | the same | **right** | The same. |
| Zulip | [configure-where-you-land.mdx:25](https://github.com/zulip/zulip/blob/1759994e4382b69b5a6bb9dbf1fe5091b76ea322/starlight_help/src/content/docs/configure-where-you-land.mdx?plain=1#L25) | Newest message | is gone, [848811fd3](https://github.com/zulip/zulip/commit/848811fd3), March 26, 2026 | false alarm | It is a choice in the phone app, which lives in another repository. The web app once had the same words somewhere else. |
| Immich | [guides/external-library.md:49](https://github.com/immich-app/immich/blob/465f601354441323a463cfc0be88baab879031f1/docs/docs/guides/external-library.md?plain=1#L49) | Scan New Library Files | is gone, [b2f2be348](https://github.com/immich-app/immich/commit/b2f2be348), September 25, 2024 | **right** | The menu now says "Scan". |
| Immich | [features/duplicates-utility.md:13](https://github.com/immich-app/immich/blob/465f601354441323a463cfc0be88baab879031f1/docs/docs/features/duplicates-utility.md?plain=1#L13) | Image size in bytes | is gone, [8c6adf715](https://github.com/immich-app/immich/commit/8c6adf715), March 26, 2026 | false alarm | It describes a rule and quotes no key. |
| Immich | [features/duplicates-utility.md:14](https://github.com/immich-app/immich/blob/465f601354441323a463cfc0be88baab879031f1/docs/docs/features/duplicates-utility.md?plain=1#L14) | Count of EXIF data | the same | false alarm | The same. |

## What it did not report

These bold words were not found in the app, now or (for Zulip, within the last year) before, so the tool did not report them. A check without the history would have reported them all. `--all` lists them. The first 40 of each:

- **Zulip**, 407 places: "Organization summary", "G (General audience)", "profile picture", "generic", "Choose", "ellipsis", "shared history", "protected history", "incoming webhook bot", "Short names", "vertical dots", "checkmark", "Convert emoticons before sending", "make it your home view", "Open links with in-app browser", "Enter to send", "Press ... to send", "First unread message", "First unread message in conversation views, newest message elsewhere", "Open message feeds at", "Network", "Use system proxy settings", "Manual proxy configuration", "PAC script", "Proxy rules", "Proxy bypass rules", "self-hosted server", "Enterprise", "Free", "sales", "partnerships", "other commercial questions", "report possible bugs", "request features", "share feedback", "report issues or share feedback privately", "#announce", "#new members", "#help", "Emoji names", ...

- **Immich**, 65 places: "Metadata", "copy", "Docker Desktop", "Visual Studio Code", "Git", "8GB of RAM", "20GB of free disk space", "Local Editors", "Cloud-Based Solutions", "Self-Hostable Options", "Clone Repository in a Container Volume", "Bind Mounts Created", "Start SSH Agent", "VS Code automatically forwards your SSH agent", "Runs post-create script", "API Server Debugging", "Ensure API is accessible", "Configure mobile app", "Flutter Widget Preview", "exactly one", "Reorganize into album", "Background App Refresh", "Execution Time (ms)", "Memory (MiB)", "Recall (%)", "Pareto Optimal", "Best suited for", "Tip", "always take a backup before proceeding!", "Admin", "Maximum recognition distance (Optional)", "high value", "Step 1", "MISSING Mode", "Step 2", "before assigning names", "/home/user/photos1", "Please report issues to the corresponding [GitHub repository][github]", "Stacks", "Add stack", ...
