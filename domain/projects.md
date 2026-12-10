# Projects

A **project** is a body of work inside one tenant — `blizzard`, `winter`, `celestial-frontier` — that the hub carries
from the moment its items are ingested, through the runner that claims them and the repositories they land in, to the
garden that tends it. A tenant holds many projects. A project is a lens over the tenant's state, not a wall around it:
the tenant is the only boundary ([tenancy.md](./tenancy.md)). Part of the [domain model](./index.md).

## A project's id, slug, and name

A project carries three things people and machines tell it apart by, and each has one job:

- **The id** is the project's identity. It never changes, and everything that refers to a project — a link, a chunk, a
  runner's declaration — holds the id.
- **The slug** is the handle people type and read: lowercase letters and digits, words joined by single hyphens. It is
  unique within the tenant, so two tenants may each hold the same slug, and it may change at will.
- **The name** is for people to read: free text, unique nowhere, and it may change at will. Nothing looks a project up
  by its name.

Wherever a project is accepted it may be named by its id or its slug; a slug is resolved to the id on arrival, and
nothing past that point holds a slug.

### Former slugs

Changing a project's slug leaves the old slug resolving to that project, so a link or a runner's configuration written
against it keeps working. The old slug keeps resolving until some project of the tenant takes it — another project, or
the one that left it — and from then on it names its new holder. A slug is never both current and former.

A configuration document is the exception. A document that declares a project by a slug some project has moved away from
is refused, naming the project that left it: applying it to that project would rename it back or leave the document and
the hub disagreeing, and the fix is to edit the document.

### A project's color

Every project carries a color, so people can tell its work apart at a glance. The color is a name from a fixed palette,
whose look is the board's to decide, or a custom shade, a `#rrggbb` the hub keeps lowercase and the board may adjust so
it stays legible. Anything else is refused, and the refusal names both forms.

A project created without a color gets the palette color fewest of its tenant's projects hold, with a tie broken at
random; a custom shade counts toward no palette color, and a color is never auto-assigned as a custom shade. The color
is stored once and never recomputed, so it changes only when someone sets it. Every door that creates or edits a project
can set it.

A color never stands for a project on its own: wherever one shows, the project's name is shown with it or carried as its
label.

### Every tenant starts with one

A tenant holds a project with the slug `default` from the moment it exists, so it can ingest, hold a routine, and give a
runner something to serve before anyone configures anything. Nothing else sets `default` apart: its slug and name change
like any other project's.

A project, once created, stays: there is no retiring one.

## What a project owns, and what it links

A project owns its scopes, routines, cadences, findings, and garden proposals, so a scope's slug, a routine's slug, and
a cadence's slug are unique within its project, and two projects never collide on the name of a sweep
([routines-and-scopes.md](./routines-and-scopes.md)). A routine's scopes are its own project's, whatever slug it names
([routines-and-scopes.md](./routines-and-scopes.md#what-refuses)), and a run's work is ingested into the routine's
project.

Forges, credentials, work sources and repositories are the tenant's, not any project's. A project reaches a source or
repository only through a link, any number of projects may link the same record, and a link never makes the record the
project's own:

- **A source link** says the project draws from that source. Closing and annotating an item still go through its source,
  whichever project carried the work.
- **A repository link** says the project's chunks may land in that repository, and grants nothing else. A repository no
  project links receives nothing.
- **A repository link may name its own branch.** The link's branch is the one the project's chunks start from and land
  into in that repository. A link that names none inherits the repository's branch, and follows it when the repository's
  changes; clearing a link's branch makes it inherit again. Everything else about the repository — where it lives, its
  credential, how work lands into it — stays the repository's, so two projects may work on different branches of one
  repository.
- **A project orders the repositories it links.** Each link may hold a position in the project's landing order, or be
  unranked. The order is the project's, not the repository's: two projects linking the same repositories may order them
  differently. Unlinking a repository takes it out of the order, and relinking it restores the position it held.
- **The built-in hub source** is one list for the whole tenant, linked to every project without being configured, and
  cannot be unlinked. Each item in it belongs to the project it was created in.
- **A forge is never linked.** A project reaches one only through the sources and repositories it links.
- **A project holds no credentials and no secrets.** A source or repository acts with the credential it names, and a
  project reaches that credential only by linking the record.

### The credential a source or repository acts with

A forge identifies a server and its kind; a **credential** identifies how one use authenticates to that server. Each
work source and each repository names the credential it acts with, and each choice is its own: reading a project's
issues need not carry the privileges that landing its changes does. A record names only a credential of its own forge.

A tenant may hold several credentials on one forge, and any number of sources and repositories may share one. A shared
credential is one thing to maintain: replacing what it authenticates with reaches every record naming it at that
record's next use. Neither a credential nor the ability to use it crosses the tenant boundary
([tenancy.md](./tenancy.md)).

A credential's forge, and how it authenticates, are fixed when it is created. What an operator has to know about a
credential is who maintains its access:

- **An externally supplied token.** The operator supplies the secret and replaces it; blizzard never renews one.
- **Provider-managed access.** The operator supplies an identity and its authorization, and blizzard obtains and renews
  the short-lived access that authorization permits, each narrowed to the use it is for and never stored.

Each credential acts as one authority on its forge, and no two credentials of a tenant act as the same authority there,
retired ones included. Every record acting as an authority shares its allowance of forge calls, and the repositories
acting as it land their writes one at a time.

A credential an enabled source or repository names is never retired from under it: the retire is refused, naming each
such record, until they are retired or name another credential. An enabled record likewise never names a credential that
is unknown or retired.

**A credential can be checked before any work depends on it.** A check asks the forge, read-only, whether the credential
can do what each source and repository acting with it needs: it makes the reads landing and ingestion make, and judges
every write from what the credential is granted, sending none. Each operation ends `proven`, `granted`, `unproven`,
`refused`, or `unsupported`, a refusal carrying its remedy. A check stores nothing and gates nothing; it records one
`credential-check` event ([operations.md](./operations.md)). One that passes does not prove a write will succeed, and
reads neither branch protection nor review requirements. What a credential refused mid-landing does to its chunk, and
how the chunk recovers, is [humans/escalation.md](./humans/escalation.md#a-refused-credential)'s.

## A chunk belongs to exactly one project

A chunk's project is set once, when its items are ingested, and never changes.

- **Grouping never crosses projects.** The refusal is [work/chunk.md](./work/chunk.md) §Grouping's.
- **An item sits in one project at a time.** An item is held by at most one live chunk, so it belongs to at most one
  project at a time; once that chunk is finished, the item may be ingested again into any project.
- **Dependencies cross projects.** A chunk may wait on a chunk of another project, as it waits on any blocker.
- **Findings follow their chunk.** Which project a finding and a proposal take, and what a proposal may cite, is
  [findings-and-proposals.md](./findings-and-proposals.md)'s.

### Which project an ingest goes into

An ingest that names its project goes into it. One that names none takes the project its sources agree on:

- every configured source among the ingested items is linked to exactly one project, and it is the same one — that
  project is used;
- the built-in hub source sits out of this agreement, because it is linked to every project and says nothing about which
  is meant;
- an ingest of hub items alone goes into the project those items were created in, when they all agree;
- anything else is refused, naming the candidate projects.

Every source the ingest draws on must be linked to the project it goes into; ingest never links a source by itself.

### Where a chunk may land

A chunk lands only in repositories its project links, as the links stand when the landing step begins. A landing into a
repository the project was not given is refused before anything is pushed, naming the repository and the project — a
refusal distinct from landing into a repository the tenant has not configured at all.

A chunk landing several repositories lands them in its project's landing order: ranked repositories first, lowest
position first, then every unranked one, each tie broken by slug. A project that ranks nothing lands its repositories by
slug. A visit takes the order, and each repository's policy and no-CI opt-in, at its first turn and keeps them across a
retry or a restart, so a reorder reaches the next visit, never one already under way. Landing otherwise behaves as it
does for any chunk.

A chunk starts from and lands into each repository's effective branch — its project's link branch, else the repository's
— and captures it with the repository's required history the first time anything needs it: at its claim, or at its first
landing for a repository it had not captured. It keeps both across every lease, retry and restart, so an edit reaches
only chunks that have not captured the repository. Chunks of any projects landing on one branch take turns; different
branches of one repository land independently.

A runner starts the chunk's work on the same branches: each repository a chunk targets arrives on its branch, and every
other repository on the runner's own. A branch the repository does not have keeps the chunk from being claimed, never
started on another branch. A runner that cannot start work on a chunk's branches is never offered a chunk whose link
names its own, and a runner that prepared on branches the chunk no longer targets is refused the chunk and tries again.

## A call that needs a project

Creating something a project owns — a scope, a routine, an operator's garden proposal, a link, a hub item — and finding
a scope or routine by its name each need a project. A call that names none uses the tenant's project when the tenant
holds exactly one; otherwise it is refused, and the refusal lists the tenant's projects. A listing that names no project
reads the whole tenant.

## Runners serve the projects they declare

A runner declares the projects it serves, and the hub offers it only chunks of those projects; a chunk of any other
project is skipped for that runner, never waited on. A runner that serves nothing is unassigned, not starved, and the
board says so.

- **The declaration begins when the runner is added.** Adding a runner may name its projects. Naming none in a tenant
  that holds exactly one project serves that project, so a runner that has never heard of projects is offered work the
  moment it is added; in a tenant of several, it serves nothing until it declares.
- **A runner that says nothing keeps what it had.** A runner that registers without a declaration keeps the one it
  holds; declaring an empty set serves nothing.
- **An entry that names nothing waits.** A declared slug that resolves to no project of the tenant serves nothing, is
  shown on the board as unresolved, and starts serving once a project answers to it.
- **A project counts as served only by a runner that can claim it.** A paused, retired, or version-refused runner, and
  one whose bindings to the project are withheld, serve it in name only: the project reads as unserved until a runner
  that can claim it is live.
- **A runner's agents are shared across its projects.** A runner binds each project it serves to a workspace and has one
  count of agents for all of them ([execution/hosts.md](./execution/hosts.md) §Bindings).

## The lens

Which project a person is looking through belongs to the whole board, not to any one view: it sits beside the tenant,
travels in the link so a shared link opens through the same lens, and every view reads it. The lens is on one project or
on All.

- **Each view decides what the lens means for it.** The board and its events narrow to the project's chunks and the
  counts follow; the runner list narrows to the runners serving the project and the unassigned ones, each still showing
  its claims across the whole tenant; setup narrows sources and repositories to the ones the project links, and the
  change log to the project's changes and the tenant-wide ones.
- **A view the lens does not touch shows the whole tenant.** The tenant's graph library, its members, its secrets, its
  forges, credentials and urgencies, and its list of projects are the tenant's; through any lens their views show all of
  it, unchanged, and carry no note about the lens.
- **Gardening records belong to a project, and All shows them all.** Through a project's lens, gardening is that
  project's scopes, routines, cadences, runs, findings, and proposals; through All, every gardening tab lists the whole
  tenant's, and a bare gardening link opens Proposals. A scope's, routine's or cadence's slug names a record only inside
  its project, so on All such a record's link names the project too, and a link that names none opens the tab's list
  with a notice, unless the tenant holds one project, where it can only mean that one. A run, a finding or a proposal
  carries an id unique in the tenant and opens in place.
- **An unknown project opens All.** A link naming a project the tenant does not hold opens the same view through All,
  with a notice.
