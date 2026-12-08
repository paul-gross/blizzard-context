# Hosts

The machine a tenant's runners live on: the host, its workspaces and their shared environments, the bindings that place
a runner's projects in them, and the subscriptions its runners spend. Spoke of the [execution hub](../execution.md).

## The host

A **host** is the one presence of blizzard on a machine. It owns the machine's workspaces and the subscriptions the
operator pays for, and runs as many runners as the operator declares. Each runner is still the unit the hub grants work
to: it claims, holds, and lands its own chunks under its own identity and its own brakes, exactly as a runner does
([./responsibilities.md](./responsibilities.md)). A runner that cannot work — a credential the hub refuses, an identity
that is not its own, a hub that no longer holds it under this host or holds it in another tenant, or a version the hub's
window does not admit — stops alone, and its neighbours carry on; it resumes once that is put right, with nothing lost.
A hub that cannot be reached changes no runner's standing.

A host is a record of its tenant at the hub, beside its runners:

- **Its identity.** The hub mints its id when an operator adds it; the id never changes and is never reused. Its name is
  for people to read, unique among the tenant's hosts that are not retired, so an add naming a taken one is refused.
- **Its own credential.** The host's credential lets it describe the machine — its workspaces, its subscriptions, where
  its panel is reached — report its subscriptions' usage, sign the operator in to its panel, and add or retire runners
  under itself. It claims no work and acts as none of its runners, and no runner's credential acts as the host. A host
  acts only on the runners it holds. It is revoked and re-issued the way a runner's is
  ([./retirement.md](./retirement.md) §Token revocation).
- **Tenant boundary.** Nothing moves a host between tenants: its operator retires it and adds another
  ([../tenancy.md](../tenancy.md) §Memberships and roles owns the rule).
- **Its report is never refused.** The host describes itself on every contact, and the hub records what arrives; a name
  another live host holds is not recorded, and the host keeps the one it had.
- **Its presence.** A host reads online while its most recent report falls within the hub's offline cutoff, and offline
  past it, exactly as a runner does ([./responsibilities.md](./responsibilities.md)); a report after the cutoff is a
  reconnect.

A runner stands under at most one host. Adding a runner under a host — whether the host asks for it under its own
credential or an operator asks from a session — gives it its id there, in the host's tenant. An existing runner can be
**adopted** into a host, and **released** from it back to standing alone, keeping its id and its credential either way;
adoption refuses a retired runner, one already under a host, and one the tenant does not hold, which it answers as
unknown. A runner released from a host that still runs it stops there, as one the hub no longer holds.

A host the hub does not hold runs exactly one runner, which stands alone at the hub and reports its own subscriptions,
as any runner with no host does ([./responsibilities.md](./responsibilities.md)).

**Retiring a host** revokes its credential and retires every runner under it, each as a runner's own retirement does
([./retirement.md](./retirement.md)): refused while any of them holds a chunk, unless forced, which releases them.
Retiring a host is final — a retired host is never enrolled again — and repeating it finishes retiring any runner it
left unretired. The runners under a retired host are how a repeat finds them, so until it has retired them that roster
holds: a retired host gains no live runner — none added, adopted, or reinstated under it — and releases only the runners
already retired, refusing any other until the retirement is repeated. A retirement takes the runners standing under the
host when it lands, and leaves alone one moved to another host before then. Any lifecycle conflict on a roster runner
while the retirement works through the others stops it at that runner — one released and reinstated meanwhile, refused
as a runner's own retirement acting on a reinstated runner is ([./retirement.md](./retirement.md) §Holdings), or one
another operator retires first. What the retirement already committed stays committed and is reported with the refusal;
repeating it finishes the remaining work under the roster as it then stands.

## Workspaces

A **workspace** is a place on the host where work happens: its environments and the standing prompt its workers are
primed with. It is the host's, not any runner's, and may serve any number of projects and runners at once. What its
environments hold — whether they already carry every repository a project links, or fetch one when a chunk first needs
it — is the business of whatever provides the workspace; binding a project to it checks none of it.

Each workspace has one pool of environments, shared by every binding to it, whichever runner holds the binding, and the
host arbitrates it; two workspaces are two pools, even when they share one place on the machine. An environment returns
to the pool only when the claim holding it releases it ([./acquisition.md](./acquisition.md) §Giving tenure back). The
workspace provider also declares how many environments one claim can use, separately from the pool's total capacity. A
workspace capable of giving a claim more than one requires a shared worker spawn root. The host reports this per-claim
limit to the hub, separately from pool capacity. The hub uses the latest report and the runner's project binding to
judge environment demand at matched peek and again at claim; where that evidence is absent, only demand one is admitted
([./acquisition.md](./acquisition.md)).

## An environment is held by one claim across the host (`bzh:environment-held-once`)

At most one claim holds an environment of a workspace at a time, whichever of the host's runners holds that claim; a
runner that has stopped working keeps the environments its claims hold, even when nothing is working in them, and none
is handed to a neighbour until its claim releases it. Two claims in one environment overwrite each other's work, and no
runner sees another's claims; only the host, which holds every runner's claims together, can arbitrate the pool, so free
environments are chosen against every runner's claims, never the acquiring runner's own alone. Each claim takes its
entire demanded number of free environments from its workspace together, or waits until all are available.

[./claim-vocabulary.md](./claim-vocabulary.md) states the environment as an operator reads it, and
`bzh:invariant-checker` in [../../architecture/crash-correctness.md](../../architecture/crash-correctness.md) audits
this invariant after every crash.

## Bindings

A runner **binds** each project it serves to exactly one workspace of its host. A chunk belongs to one project, so the
runner claiming it already knows the one workspace its work will happen in; the route locates it
([./acquisition.md](./acquisition.md) §The route). A runner's bindings are its declaration of the projects it serves
([../projects.md](../projects.md) §Runners serve the projects they declare).

- **One count of agents, shared.** A runner has a single count of agents, shared by every one of its bindings; a binding
  fixes only the workspace its project runs in. Any free agent works whichever project the hub's ready queue ranks next
  among those the runner can take, so the queue's order alone decides which project an agent serves and a full project
  never stands in front of another's work. A runner with bindings states the count itself: one stating none halts before
  it registers. A runner serving nothing needs no count.
- **Agents are not environments.** The count is separate from how many environments a workspace holds: an agent whose
  next project's workspace cannot satisfy the chunk's full environment demand waits until enough are free, and the
  runner looks to projects whose workspaces can satisfy their work.
- **Live binding edits are checked before acceptance.** A binding naming a workspace the host does not hold, or a
  subscription outside the host roster, is refused without disturbing the current settings or running work. A valid edit
  affects future claims, not a held binding.
- **The workspace is fixed for the chunk's tenure.** Recovery, release, and resume work in the workspace the chunk was
  claimed through; a binding changed later affects only the next claim.
- **One project, one binding.** A runner that binds the same project twice by name halts before it registers. Two
  distinct entries the hub resolves to one project leave the runner registered but claiming nothing until one is
  removed.
- **A binding the host does not serve never halts a runner.** A binding naming a workspace the host holds no active
  record of claims nothing, while the runner keeps running and its other bindings keep claiming; a runner naming a
  subscription the host holds no active record of runs as naming none — it declares no subscription and no
  subscription's usage throttles it. A host serving no workspace runs its runners and claims nothing. A settings write
  that names either is refused. There is no default workspace: a host serves only the workspaces it holds.
- **Checked against the host twice.** The host refuses the write above; the hub checks again against what the host last
  described: it offers no work through a binding whose workspace the host has not described, and none at all to a runner
  whose subscription is outside the host's roster. The hub flags such a binding rather than refusing it — the runner
  keeps registering — and flags nothing while the host has never described itself. A claim is judged the same way,
  against the host as it stands at the claim: one made through a flagged binding, under a subscription outside the
  roster, or through a workspace other than the one the runner binds the chunk's project to is refused, while a route
  already held keeps the workspace it was claimed with.
- **Declaring no bindings is not declaring an empty set.** A runner that registers the projects it serves and no
  bindings at all is offered and admitted work of every project it serves, through whichever workspace it claims with:
  the roster check on its subscription still applies, and nothing is judged on the workspace. A runner that declares an
  empty set of bindings has bound no project, so it is offered nothing and its every claim is refused.

## Subscriptions

A **subscription** is a plan the operator pays for, declared once on the host. Any number of the host's runners may
spend one; a runner spends at most one, and a runner paid for some other way spends none and works exactly as well.
Naming a subscription is the operator's word about which plan pays for a runner's work, not a wire blizzard runs:
blizzard never hands a worker a plan's credentials, and a runner's harnesses constrain nothing about which plan it
names.

The host samples each subscription whose provider it has a sampler for once, however many runners spend it — one that no
runner spends included — and reports it to the hub once, as the host's. A subscription of any other provider is declared
and spent all the same, and simply goes unsampled: no sample is attempted, so none fails
([./throttling.md](./throttling.md) owns how its holds lift without one). The host's entry shows each subscription once,
naming the runners spending it, by the same rules a runner's entry follows
([./responsibilities.md](./responsibilities.md)); a runner's own entry shows the usage of the subscription it spends,
and nothing for a runner spending none. An exhausted subscription holds back every runner spending it and no other —
`bzh:subscription-floor-reach`, owned by [./throttling.md](./throttling.md).

The host identifies the account behind each subscription it samples, without revealing it. The hub recognises
subscriptions on different hosts as one plan when that identity matches, and does so for display alone: an exhausted
plan still holds back only the runners of a host whose own sample shows it. A subscription that is unsampled, or whose
account could not be identified, is never taken to be the same plan as another.
