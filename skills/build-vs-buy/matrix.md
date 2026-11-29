# Build vs Buy Decision Matrix

Version 1.4 (starting weights; scoring rules clarified 2026-11-28, no weight changed). Written to be handed to Claude Code so it can run the evaluation and report a score. The person running the evaluation is called the owner.

## Purpose

Before building any new piece of a project, evaluate whether to build it or adopt something that already exists. Every score must come from a checkable condition below, not a gut feel. Claude Code should gather the evidence (release dates, pricing pages, feature lists, docs), state the evidence next to each score, and flag any score it could not verify.

Options to evaluate: each candidate tool or platform, plus the build option (the owner's own code or script). A self-hosted open source tool is a candidate like any other. A hosted (cloud) version and a self-hosted version of the same tool are separate candidates and are scored separately.

## Step 0: Declare the context first

Before looking at any tool, write down all five of these and do not edit them after seeing the candidates. If any is missing, stop and ask the owner.

1. Must-have list for the job. Separate the list into must-haves now, deferred must-haves (required later, not today), and nice-to-haves. Deferred must-haves do not fail the gate, but an option that would be painful to extend to them loses a point on Fit. Nice-to-haves do not affect Fit.
2. Target environment: production, or a lower one (dev, test cluster). Pre-release software (an unstable beta or alpha) may be considered only for a lower environment, and only because it was declared up front. In production, an unstable beta or alpha fails the gate. The declared environment goes in the decision record so it cannot quietly drift upward later.
3. Business stage: pre-revenue, break-even or steady, or strong revenue. This sets the stage modifier on the cost score (see Monetary cost).
4. Expected growth: the volume or user count the owner expects to reach, for example ten times the current level. This is the yardstick for the scaling modifier on Fit.
5. Stack summary: what already runs, which deployment and operating models are in use, and which policies or guardrails constrain new tools. It is drafted from the repo docs, confirmed by the owner, and locked with the other items. Integration alignment is judged against the stack summary's policies and guardrails.

## Scoring conventions

These apply to every factor.

- Scope: every factor except Unused baggage scores the setup that meets the must-haves now. Deferred must-haves count only through the deferred modifier on Fit.
- An estimate with a number is scored on that number. Being unverified sets the status, not the score.
- For a range, use the end that gives the lower score. A value on a cutoff takes the better score.
- When a report gives separate figures for parts of the work for the must-haves now, their upper ends add up. Do not add alternative approaches, parts already inside a total, deferred work or waits.
- A scorer does only this arithmetic: adding separate estimates as above, calculating the percentage of features used, converting a figure to the unit a factor uses (such as hours to days, or a yearly price to monthly), and comparing each limit with 5 times the expected growth for the scaling modifier on Fit. To compare with a daily cap, divide the expected monthly volume by 30, unless the report gives a peak daily volume for the expected growth, which is used instead. score.py does the rest.
- Use the most conservative defensible score only when the report gives no figure or fact to score.
- Unpriced extras and unchecked prerequisites do not move a band. Name them in the reason.
- A day is a working day of 8 hands-on hours, and 5 working days are a week. This applies to Install effort, Time to value and switch time under Lock-in.
- Hands-on time: Install effort, Time to value and switch time under Lock-in count hands-on work only. Person and AI time are treated the same, and a figure is not adjusted for who does the work. Waiting is not work, for example DNS or route propagation, compute starting up, a vendor's account or access approval, or sender reputation warm-up. Hands-on work needed because of a wait still counts. Name each wait the report gives in the reason. The final record lists waits for the reviewer without changing any score.

## Step 1: Hard gates (pass or fail)

An option that fails any gate is out, regardless of score.

- Every must-have now is achievable (otherwise Fit would be 1).
- Security veto: if the final Security score (see below) is zero or less, the option is vetoed.
- Environment match: pre-release software is out of production.

## Step 2: Score each factor from 1 to 5

Higher is always better for the owner (easier, cheaper, safer, lighter). Scores are clamped to the range 1 to 5 after modifiers, except Security, which can reach zero or below to trigger the veto. Fit also has a floor on its final score (see Fit).

### Fit
- 5: every must-have is met out of the box.
- 4: one or more must-haves need a small configuration workaround.
- 3: one or more must-haves need a plugin, or exactly one needs custom work.
- 2: two or more must-haves need custom work.
- 1: a must-have cannot be done.
- When more than one of these applies, the lowest score wins.
- A plugin is an existing add-on the owner installs. It is not custom work.
- Count each must-have separately, as the locked context splits them.
- Custom work is code the owner must write to supply a capability that nothing off the shelf provides in that design. The build option is held to the same test.
- Calling a product's API or SDK, and standard setup such as DNS records or account approval, are neither custom work nor a workaround. A workaround is configuration that gets around something the product does not do directly.
- Note: use the pricing tier that actually meets the must-haves, not the free tier if a must-have is paywalled.
- Deferred must-haves: minus one if the option would be painful to extend to them later.
- Scaling modifier (plus or minus one), judged against the expected growth declared in Step 0:
  - Plus one if the report shows that every limit on the scored plan, daily caps included, allows at least 5 times the expected growth with no later plan change, configuration change or quota request, or shows there is no cap.
  - Zero if the option holds the growth but headroom is under 5 times, needs a change or request, is not published, or the report names another limit on growth.
  - Minus one if the owner would outgrow it and have to migrate. It always applies then: an interface the owner controls does not remove it.
  - One-time setup needed to launch is not a later change. The multiple of 5 is a starting value, expect to tune.
- Floor: when every must-have now can be done, final Fit is at least 2. Record every modifier that applies; the floor is applied to the final score, not to base plus modifiers.

### Unused baggage
- Count the features that would actually be used against everything the tool offers, and score by percentage used.
- 5: 90% or more used. 4: 70 to 90%. 3: 50 to 70%. 2: 30 to 50%. 1: under 30%.
- Keep it simple: count features, do not try to weigh each one. For the build option, score 5.

### Install effort
- 5: up to 2 hours.
- 4: up to 2 days.
- 3: up to 5 days.
- 2: over 5 days.
- 1: needs special infrastructure or expertise the owner does not have. The report must state the need; an unknown does not count.

### Integration effort
- An existing service is something deployable that the stack summary lists as running. Time is not part of this factor.
- 5: no change to the existing setup, only deploy it.
- 4: config changes only, with no code: any number of config entries or policy exceptions. Secrets, DNS records and tables count as config entries.
- 3: code or an adapter in one existing service, plus any config, secret, DNS or table additions it needs.
- 2: code changes in two or more existing services, or a new component the owner must run that connects to the existing setup. A service the owner writes and deploys separately counts as a new component. A hosted service the owner does not run does not.
- 1: forces a change to how something existing works (auth model, deployment flow).
- When two conditions apply, the lower base wins.
- Automatic minus one if it needs credentials or network access that breaks an existing policy or guardrail named in the stack summary.
- Alignment modifier (plus or minus one): judge only what the new product brings. The owner's own app code reusing something in the stack does not count. Check in this order and stop at the first match:
  1. Plus one if the option reuses a product the owner already runs and adds no other new component. This check never applies to the build option.
  2. Minus one if meeting the must-haves now requires any of these from the new product: a setting whose main copy lives in the product rather than the repo, the product's own query language, or a login system for the people operating it (a vendor account they must sign in to counts). Optional dashboards and features do not count. An API key kept in the stack's secret store does not trigger this by itself.
  3. Plus one if the option adds at least one new component and every new component is configured and deployed the way the stack already does it.
  4. Zero if none of these.
- When an option reuses a running product and also adds a new component, checks 2 to 4 judge the new component.

### Maintenance effort
- Hours per month for upgrades, patching, and babysitting, including breaking upgrades averaged out. CVE frequency is not scored separately because patching is assumed to be mostly a version bump in the declared stack. If the stack summary says otherwise, state it and adjust the hours.
- 5: up to 1 hour per month.
- 4: up to 2 hours.
- 3: up to 4 hours.
- 2: up to 8 hours.
- 1: over 8 hours.
- Ownership-risk modifier (plus or minus one):
  - Minus one if the code or config is the owner's alone and sits in a sensitive area such as secrets or auth, because nobody reviews it.
  - Zero if it is the owner's alone but low stakes.
  - Plus one if a community or vendor shares the load, but only if the project passes the staleness check (release or meaningful commit within the last year). If it fails, the bonus falls back to zero.
  - If the project is more than two years stale, the modifier is minus one, because the owner would inherit an abandoned codebase.
- Maturity modifier (zero or minus one): minus one only when the prerelease status is unstable_beta or alpha. A beta is unstable if breaking changes shipped in the last six months, or pricing and features are still moving. Price changes to a stable release do not count. There is no special alpha rule: an alpha scores itself down through this modifier and the Security score, and it is already barred from production by the environment gate.

### Dependency count
- Count every new product that would have to be deployed, upgraded, or monitored separately. A sync layer plus a store behind it counts as two.
- 5: zero new products (reuses something already run). 4: one. 3: two. 2: three. 1: four or more.
- A hosted service counts as one new product. Parts shipped as one product count as one.
- A separate required product, such as a database or proxy, counts unless the stack summary says one is already running. Optional parts do not count.
- Services the owner writes and ships from the existing repo are not new products.
- Modifier (plus or minus one): plus one if the dependency is stateless and easy to swap out (no new product holds state, vendor-held state included, and each can be swapped in up to 1 day), minus one if the owner must back up or keep highly available state held in a new product. Adding data to a database that already runs does not trigger it, and neither does state held by a vendor.

### Lock-in and exit cost
- Score the switch time. For this factor, assume every option sits behind an interface the owner controls, because an adopted vendor must be wrapped in one. The final record states this assumption.
- 5: up to 1 day, with data and config in open formats or in the owner's own systems; otherwise 4.
- 4: up to 2 days.
- 3: up to 5 days.
- 2: up to 15 days.
- 1: over 15 days, or data the owner needs to keep has no practical export.
- A missing export tool or a proprietary API goes in the reason. It changes the score only through the switch time or the conditions above.
- Lock-in asks how hard it is to leave. The scaling modifier on Fit asks whether the option will still fit after growth. They are separate.

### Monetary cost
- Dollars per month at the owner's current scale, for the tier that meets the must-haves.
- 5: exactly 0 dollars. 4: any paid amount up to $10, even cents. 3: up to $50. 2: up to $200. 1: over $200. The stage modifier then applies.
- Free self-hosted still carries its effort in the other factors, so do not double count it here.
- Stage modifier, set once per evaluation from the declared business stage: minus one when pre-revenue (every dollar hurts), zero at break-even or steady, plus one when revenue is strong enough that paying for convenience is fine. It applies to the cost score only. It does not touch the effort scores, because hosted options already score better on install and maintenance and a second nudge would double count.

### Time to value
- How much hands-on time until it is working. For the build option, use the build estimate.
- 5: up to 1 day.
- 4: up to 5 days.
- 3: up to 15 days.
- 2: up to 40 days.
- 1: over 40 days.

### Security
- Start at 5. Subtract one for each that applies: it holds or touches secrets, it exposes a new network surface, it needs elevated cluster permissions. Elevated means the option requires cluster-wide roles, privileged or host-level access (host networking included), or cloud account admin rights. Database rights do not count, nor does a documented default that the report says can be replaced.
- Staleness modifier, based on the last release or meaningful commit: plus one if within six months, zero if within a year, minus one if between one and two years, minus two if over two years.
- The build option is the owner's own code, so skip staleness, but still apply the three subtractions.
- If the final number is zero or less, the option is vetoed. Do not clamp this one before checking.

### Core-ness (context only, not scored per tool)
- Ask: is this what makes the product distinctive, and would a customer notice or care if it were built differently?
- Record core or not core, with the reason, as context for whoever decides. It is not added into the weighted total.

## Step 3: Weights (starting weights, expect to tune)

Weights say how much each factor matters. Scale of 1 to 3.

- Fit: 2
- Unused baggage: 1
- Install effort: 1
- Integration effort: 1
- Maintenance effort: 3
- Dependency count: 2
- Lock-in and exit cost: 1
- Monetary cost: 1
- Time to value: 2
- Security: 3

Total weight is 17, so the maximum weighted score is 85.

## Step 4: Calculate

1. Multiply each factor score by its weight.
2. Add them up.
3. Divide by 85 to get a percentage.

Higher percentage means that option is better for the owner. Compare options against each other, and also read the percentage:

- Under 40%: weak option.
- 40 to 60%: genuinely mixed.
- Over 60%: strong option.

Options that passed the hard gates are ordered by percentage, highest first, then by name alphabetically, ignoring case. Equal percentages are ordering only, and the order is not a recommendation. If the top two are within about 10 points, flag it as a close call.

## Step 5: Record the analysis

Write down, in the analysis record (the agent writes it as final.md plus one file per option; the owner makes the decision):

- The must-have list (now, deferred, nice-to-have), the declared environment, business stage, and expected growth, each option's scores with the evidence behind them, and the ordering and flags.
- The conditions that would make the owner revisit the decision (for example the number of secrets passing a threshold, a new requirement like audit trails, the business stage changing, or volume nearing a free-tier ceiling).
- Exit notes: how to switch away from each option.
- Wrap any adopted vendor behind an interface the owner controls. Lock-in scores assume this.
- Waits for each option, listed and not scored.

## Considerations for the decision maker

This analysis is one data point. Whoever reviews it, whether a solution architect, engineer, project manager or someone else, is responsible for weighing it against other factors and making the decision. The points below are optional. They don't affect scores, ordering or flags.

- When options are close, you might prefer the simplest one behind an interface you control, and plan to mature into the hosted option later.
- Core-ness: when something is not core, many teams lean buy or adopt; when it is core, they lean build.
- For a mixed result (40 to 60%), a short decision memo before choosing can help.
- Staged decisions: some decisions are a path, not final. One path is to build or adopt the simplest option now and re-run the matrix when the business stage changes (for example once revenue arrives) or volume grows. The stage modifier is what makes the same matrix give a different answer later. The scaling modifier flags, up front, that an option will need to be replaced, so the swap can be planned.

## Quick version (small decisions)

For small choices, skip the full matrix: write the must-haves, declare the environment, run the security veto, then score only Fit, Maintenance effort, Dependency count, Time to value, and Security with their normal weights. Compare the percentages of those five.

## Worked examples

See `docs/examples/`. They illustrate the method on two small decisions and were scored before the stage, maturity and scaling modifiers were final, and before v1.4.

## Tuning notes

- The weights above are version one. After the first few real uses, compare where the matrix steered the decision against how it felt afterward, and adjust the weights.
- Claude Code should never silently change a scale or weight. Propose changes and record them with a date.
- Gaps found so far and now covered: no sense of business stage (stage modifier), no maturity signal (maturity modifier), no environment declaration (Step 0), no handling of deferred requirements (Step 0), no sense of growth headroom (scaling modifier on Fit and expected growth in Step 0).
- v1.3 (2026-11-24): wording generalized so the matrix carries no project-specific stack names. Stack facts come from the confirmed stack summary (new Step 0 item 5). No scale or weight changed.
- v1.4 (2026-11-28): rules added from drift test data. No weight changed.
  - Scoring conventions: factors score the must-haves now; rules for estimates, ranges, sums and unknowns; hands-on time only, with waits listed and not scored; cutoffs without gaps for Install, Time to value, Maintenance and Lock-in.
  - Fit: defines custom work, gives scaling plus one only with 5 times published headroom, and adds a final-score floor of 2 when every must-have now can be done.
  - Integration: bases describe what changes, not how long it takes; alignment judges only the new product, in a fixed order.
  - Dependencies: counts third-party products, not the owner's own services; the stateful minus one covers only state the owner must back up or keep highly available.
  - Maturity, elevated permissions and paid-cents cost are made explicit.
  - From the branch review (2026-11-29): Fit bases cover every mix; scaling minus one always applies, even with an owner-controlled interface; switch time excludes waits; the allowed arithmetic is listed; Integration and Dependencies wording on new components, required product features and new state is tightened.
  - From the PR review (2026-11-29): a range takes the end that gives the lower score; the scaling headroom comparison is allowed arithmetic; score.py rejects Fit base 1 when every must-have now can be done; Integration base 4 covers any number of config-only changes; the alignment plus one needs a new component or, never for the build option, a reused product.
  - Neutrality: ordering is percentage then name; no winner; core-ness is context; advice moved to Considerations for the decision maker.
