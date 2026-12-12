# Responsibilities

Which party owns each piece of execution, and what a runner's registry entry reports. Spoke of the
[execution hub](../execution.md).

The hub orchestrates the fleet's work: it owns chunks, graphs, artifacts, and the registry, and it grants work. A runner
executes work on its host's machine, with each project it serves bound to one of the host's workspaces
([./hosts.md](./hosts.md)): it claims chunks, acquires environments, drives workers through node-steps, and reports the
facts. All contact is initiated from the machine, by a runner or its host; the hub never reaches into a runner's
machine.

The hub is designed to hold references to code, never code, and holds conversation only as the transcript lane's capped
segments — rule `bzh:never-code`, owned by [../artifacts/never-code.md](../artifacts/never-code.md).

The hub adds every runner: it mints the runner's id when an operator adds it or its host asks for one, and a runner has
no identity before that, nor any way to create one. The id never changes, and it is the runner's identity everywhere —
every route, every fact the runner authors, every operator action. The runner's name is its own and display-only: not
unique, keyed on by nothing. A registration that declares no name, or a blank one, keeps the name the hub holds; its
capabilities are superseded on every registration, even when empty. A runner added but never registered is reported as
never connected, with no capabilities, which is not the same as offline. Until its first registration a runner claims
nothing; after it, the runner keeps its id and name across a restart even while the hub is unreachable. A runner is its
tenant's record, not any project's; what joins it to the projects whose chunks it is offered is its declaration of the
projects it serves, which [../projects.md](../projects.md) §Runners serve the projects they declare owns. The entry
reports the declaration as the hub resolved it, each entry beside the project it names, and the runner keeps that answer
as its own.

A runner's registry entry derives everything observable, never stored flags: liveness from its most recent contact, each
brake from the newest fact in its own stream — rule `bzh:facts-not-status`, owned by
[../../architecture/system-shape/store-facts.md](../../architecture/system-shape/store-facts.md). Whether the runner is
retired derives the same way, from its newest lifecycle fact ([retirement.md](./retirement.md)).

A runner reads online while its most recent contact falls within the hub's offline cutoff, and offline past it; a
contact after it is a reconnect. The cutoff is a hub-wide setting an administrator changes, five minutes unless changed,
and a change reaches every runner's next reading without a restart. A host's presence follows the same cutoff
([hosts.md](./hosts.md)).

The entry also reports its own capabilities: every coding-harness binding the runner can execute right now, one member
per harness id, each carrying that harness's observed version, the tier ids it can resolve, and an availability state
the runner computed about itself — a missing binary, an incompatible or unmapped configuration, an unknown harness
version, a failed provider authentication, a failed conformance selftest, or an incompatible harness version (one the
binding does not admit, or classifies as blocking) all withhold it, never reported as a reason to the hub, only as the
flag itself. A version is unknown where a binding declares the versions it supports and the runner could not observe
one, or where a binding that also classifies the versions it admits could not classify the one observed. Availability is
the same kind of fact the brakes above are: a runner's own assertion, superseded whole on its next registration, never a
condition the hub derives from other rows or from a capability's absence over time.

The entry also reports the version the runner last registered with and where the hub's compatibility window places it:
within the window, unversioned, or refused and why. A registration the window refuses still records that judgement, and
the runner claims nothing until a later registration is admitted.

During a hub-first upgrade, a supported older runner interprets a claim denial as the same outcome it would have before
the hub upgrade, so the denial does not misdirect its work or strand it.

The entry also reports why the runner is declining: one reason for each throttle saying no to new work right now — the
throttle, the reading, the subscription it concerns, and when its hold expects to lift — and none while a brake holds
the runner or when nothing says no. Like capabilities, it is the runner's own assertion, superseded whole on every
registration, never a setting and never derived by the hub; a runner that reports none, or predates the report, is shown
declining nothing.

The entry also reports subscription usage. A runner under a host the hub holds declares no roster of its own: its entry
shows the usage of the one subscription it spends, as its host reports it ([./hosts.md](./hosts.md) §Subscriptions). A
runner standing alone reports its own, keyed off its declared roster: at registration a runner declares its subscription
roster — slug, name, and provider — and the next registration replaces the whole roster, the same way capabilities does.
While a roster is declared, the entry carries exactly one member per declared slug, whatever the age of its sample: a
never-sampled or long-stale slug is still a member. Each member is reported under its own identity — a runner-unique
slug and an operator-facing name — carrying its newest reported sample, with the time that sample was taken, and its
newest reported miss, with the miss's own reason. A slug no longer declared is no longer a member, even though its
sampled and missed reports persist and resume the moment it is redeclared. A lapsed credential takes precedence: when a
subscription's newest miss is a lapsed credential newer than its newest (or absent) sample, that condition is set on the
entry, and a surviving sample's own fields stay on the entry alongside it — only a slug that has never sampled at all
carries no windows with the condition. A fresh sample, or a later miss for any other reason, clears a lapsed condition;
a miss for any other reason sets no condition — including a reason outside the set the hub knows, which the hub still
accepts as a miss and reports without a named reason. What the board shows of the entry — the lapsed notice in place of
the bars, a named miss reason on a row with no sample — is its own presentation. A runner that has declared no roster at
all uses the roster-less fallback instead: a member stands while its sample passes the staleness gate, or independently
while a lapsed-credential miss newer than it does, with the same surviving-sample rule once admitted either way. Either
way there is never a fabricated zero, and the collection stays advisory: neither granting a chunk nor anything else the
hub decides reads it. How old counts as too old to still show is a board presentation matter, not stated here.
