# Vibe Science on X — publishing setup

Status: X account @VibeScience_ verified through vidIQ. Buffer API verified; issue #2 accepted into its queue. Actual delivery through Buffer is not yet verified.

Display name: Vibe Science. Actual username: @VibeScience_. Bio: Open science for curious minds. AI-assisted research, bold hypotheses, reproducible experiments. Curiosity is the starting point. Evidence is the deciding factor.

## One-time setup (owner)
1. Sign in to the existing dedicated X account https://x.com/VibeScience_ in the browser. Configure any required automation disclosure and human-managed account association: https://help.x.com/en/using-x/automated-account-labels .
2. Create/sign into https://buffer.com/ and connect **only the intended Vibe Science X channel**. GitHub Actions assigns the next unoccupied day at 10:00 Europe/Stockholm using customScheduled; Buffer's native weekly schedule is not modified. Review applicable plan/queue/API limits and the X automation rules: https://help.x.com/en/rules-and-policies/x-automation .
3. Create a Buffer API key with permission to create posts: https://support.buffer.com/en-us/articles/how-to-create-your-buffer-api-key-ShIgYVwM6j . GitHub Actions discovers the channel automatically and verifies both its handle and numeric X account ID. The Verify Buffer connection workflow uses read-only API calls.
4. In repository Settings → Secrets and variables → Actions, create repository secret BUFFER_API_KEY. BUFFER_X_CHANNEL_ID is optional; when set it must match the automatically discovered channel. Never commit or paste the API key into chat. Set repository variable X_AUTOPUBLISH_ENABLED to true only after verification and owner approval. Leave it unset/false to disable sending.
5. In Actions → Queue Vibe Science posts on X → Run workflow (main), select issue_number 2 and dry_run true. Inspect preview. After Buffer is connected and the channel verified, enable X_AUTOPUBLISH_ENABLED, run issue 2 with dry_run false, and verify queue acceptance and eventual X publication. Queue issues 3–8 individually after the first successful test. Use one daily posting slot at 10:00 Europe/Stockholm, starting December 8, 2026 or the next available future date. Do not separately post the same text manually and via the workflow.

## Migration from vidIQ (December 6, 2026)
The introductory post was published at https://x.com/i/status/2129655980090700036. Issue #1 was published at https://x.com/i/status/2129863654250082323. Keep both out of Buffer, including when a manual workflow is run. The file social/x-external-publications.json enforces these holds. Both initial posts are verified published. Issues #2–8 remain unsent drafts in vidIQ; do not activate them there. Buffer should send only those seven remaining posts and future authorized issues. No further vidIQ credits are required for Buffer delivery.

Buffer Free: up to three connected channels and ten queued posts per channel, with one API key and a documented API allowance of 1,000 requests per connected channel per 30 days (up to 3,000). Review https://buffer.com/pricing for current terms. A published post frees its queue slot.

## Automatic mode
New issues authored by psalovsky queue once on creation; external contributions queue only when the owner adds the share-on-x label. Create the label in GitHub if using that path. Titles are rendered as neutral research discussion announcements (no invented scientific conclusion), and curated launch texts are used for existing topics. No automatic mentions, replies, follows or re-posting on edits. Only the canonical public Vibe Science repository is used. Automation does not use or disclose private research repositories.

The workflow records a GitHub bot receipt on the issue before contacting Buffer (intro uses issue #6). Buffer's successful response updates the receipt; inspect Buffer for actual delivery. A pending receipt after an interruption is deliberately not auto-retried. Check queue and sent history before removing a pending bot receipt and manually retrying; never remove a successful receipt. If posting manually, do not also enqueue via this workflow. Buffer API limits or rejected posts require reconciliation. No credentials in logs.

GitHub Actions uses the default branch and triggers on issues opened or owner label approval. Public issue authors cannot access secrets or auto-queue unapproved content. GitHub allocates posting dates, Buffer handles delivery and X OAuth. Channel-wide job concurrency serializes scheduling; if GitHub cancels a pending workflow during a burst, rerun the missed issue manually. See https://developers.buffer.com/guides/posts-and-scheduling.html . Free plan limits apply; no paid services are ordered by adding this code.

## Status
Run Verify Buffer connection on main and confirm success before enabling X_AUTOPUBLISH_ENABLED. This verifies account identity and queue state, but not write permissions. Issue #2 queue acceptance was verified. The one-time Complete Vibe Science launch queue workflow reschedules #2 and queues #3–8, checking all seven posts. Verify actual delivery separately. No claim of an active X channel, queue or successful publication until confirmed.
