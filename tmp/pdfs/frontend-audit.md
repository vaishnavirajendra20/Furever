# Furever frontend source audit

Audit date: 18 November 2026. Repository: `E:/Furever`. Scope: the current working-tree frontend, excluding `SUBMISSIONS` entirely. This report describes source behavior, including existing uncommitted changes; it is not an audit of a clean Git revision or a deployed build.

All 55 files under `frontend/src` were read: 14 page modules, 15 components, five hooks, 13 library modules, five CSS files, the generated evidence types, and the two application entry files. Also inspected: `frontend/package.json`, TypeScript configurations, `vite.config.ts`, `index.html`, the frontend README, and the controlled loading-test server. Repository handoff and current-plan context were consulted. Application source was not edited. This documentation file is the only intentional change made for the audit.

Evidence convention: references identify current source files and one-based line numbers. Findings marked **implemented** follow directly from handlers, rendered elements, or CSS. **Limitation** identifies missing frontend behavior or a concrete state/cascade problem. **Backend-dependent claim** means the frontend sends a request or displays a statement, but this audit does not establish server enforcement, model accuracy, delivery, privacy guarantees, or production readiness. No browser rendering, screen-reader testing, real account mutation, model execution, or end-to-end workflow was performed.

## 1. Application structure and route inventory

The application is a React 19 / TypeScript / Vite single-page application using React Router. Runtime dependencies are React, React DOM, and React Router; there is no charting, component-system, animation, state-management, or query-cache dependency. The mood chart is authored directly as SVG. Pages are statically imported, with no route-level lazy loading or Suspense boundary. The application mounts in React StrictMode. Sources: [package.json](E:/Furever/frontend/package.json), [main.tsx:1](E:/Furever/frontend/src/main.tsx:1), [App.tsx:1](E:/Furever/frontend/src/App.tsx:1).

`BrowserRouter` wraps the legacy contributor `AuthProvider`, an offline banner, the main navigation, and a focusable main region. There is no global error boundary. On pathname changes the application scrolls to the top and focuses `main`; query-only changes do not trigger this behavior. All routes share the navigation, including account forms and assistant screens. Source: [App.tsx:24](E:/Furever/frontend/src/App.tsx:24).

| URL | Actual rendered behavior | Access / context |
| --- | --- | --- |
| `/` | Redirects to `/registry`, replacing browser history | Public |
| `/registry` | Text search plus embedded photo identification | Public |
| `/find-dog` | Redirects to `/registry`; no independent identification page at this URL | Public |
| `/report` | New/existing street-dog sighting, connected preview, explicit save consent | Public; query can initialize existing code |
| `/found-report` | Found-dog photo, general area, optional notes, advisory match response | Public |
| `/registry/dogs/:dogId` | Shared care passport, history, photos, observations, follow action | Public read; contributor token for observation review |
| `/registry/follows/:trackingToken` | Passwordless tracking preferences and revocation | Possession of link token |
| `/registry/dogs/:dogId/chat` | Guided care assistant with registry ID | Public assistant context |
| `/login` | Account-type choice, not a credential form | Public |
| `/owner-login` | Pet-owner login or registration | Owner credentials |
| `/contributor-login` | Legacy registry-review login | Separate legacy dog/contributor credentials |
| `/my-dogs` | Pet list, creation, archive, assistant entry | Requires locally stored owner token; server checks requests |
| `/my-dogs/:dogId` | Private pet portfolio and record management | Owner-token requests, selected pet ID |
| `/my-dogs/:dogId/timeline` | Full private timeline with client filters and pagination | Owner-token requests, selected pet ID |
| `/veterinarian-portal` | Veterinarian credentials or granted-pet workspace | Separate veterinarian token |
| `/triage` | Guided assistant; optional `privateDogId`, `lost`, or `found` query context | Anonymous or available contributor/owner token |
| `/profile`, `/result/*`, `/assist/*`, `/history/*`, `/scans/*`, `/veterinarians/*`, `/medication/*` | Redirect to `/registry` | Legacy paths are not working feature pages |
| Any other path | Redirect to `/registry` | No explicit 404 page |

Source for the complete route table: [App.tsx:41](E:/Furever/frontend/src/App.tsx:41). `RegistryMatchPage` remains a page-named module but is rendered inside `RegistryPage`; it is not directly registered as a route.

## 2. Shared navigation, sessions, and shell behavior

### 2.1 Navigation

The brand is a star-like glyph in a pink circular mark followed by “Furever”; clicking it opens the Registry. Three public navigation actions always exist: Find a street dog, Add a sighting, Report found dog. Signed-out navigation adds Sign in. A detected owner session adds My Dogs and Log out; a veterinarian session adds Veterinarian workspace and Log out. The active route uses React Router `NavLink`; Registry matches exactly, while account paths can remain active on descendants. There is no footer, breadcrumb system, pet switcher, notification center, account settings, or global search. Source: [MainNav.tsx:4](E:/Furever/frontend/src/components/MainNav.tsx:4).

At widths up to 760px, a Menu button opens a compact right-anchored popover. It carries `aria-expanded`, `aria-controls`, and an open/close accessible label. Following a link closes it. Changing pathname or query closes it because the recorded open location no longer matches. Escape on the toggle closes it; Escape inside the navigation closes it and restores focus to the toggle. There is no outside-click handler, focus trap, backdrop, or explicit focus transfer on opening. It is ordinary navigation, not an ARIA application menu. Sources: [MainNav.tsx:26](E:/Furever/frontend/src/components/MainNav.tsx:26), [clay.css:374](E:/Furever/frontend/src/styles/clay.css:374), [motion.css:70](E:/Furever/frontend/src/styles/motion.css:70).

**Cascade detail:** clay CSS declares the closed mobile links `display:none`, but later `motion.css` sets `.main-nav-links { display:block }` and its mobile rules hide closed links with visibility, opacity, and translation. The final closed popover is positioned and hidden; it is not simply the original display-none implementation. Desktop navigation stays in normal flow rather than sticking over content.

### 2.2 Three independent account systems

1. **Contributor/legacy dog auth:** `ivp-auth-token` is persisted by `AuthProvider`, revalidated using `GET /dogs/me`, and exposed through `useAuth`. Any revalidation failure clears this token. Registration/update/logout functions exist in the provider, but the routed contributor page only offers login. The global “Checking your sign-in” message refers to this system. Sources: [AuthProvider.tsx:14](E:/Furever/frontend/src/components/AuthProvider.tsx:14), [useAuth.ts:15](E:/Furever/frontend/src/hooks/useAuth.ts:15), [App.tsx:40](E:/Furever/frontend/src/App.tsx:40).
2. **Owner auth:** `furever-owner-token` is written directly by the owner login page and read directly by pet pages. There is no shared owner-auth provider or global owner-session revalidation. Pet pages use API responses to determine actual availability. Source: [OwnerLoginPage.tsx:19](E:/Furever/frontend/src/pages/OwnerLoginPage.tsx:19).
3. **Veterinarian auth:** `furever-veterinarian-token` and cached `furever-veterinarian-session` are managed by the veterinarian page. It validates access by fetching granted pets. Any failure fetching that list clears the local veterinarian token, including a possible temporary network/server failure. Source: [PrivateVeterinarianPage.tsx:32](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:32).

The navigation chooses an account using `furever-active-account`, then falls back to the existence of owner and veterinarian tokens. Token existence is not evidence of validity. Logout clears only the active owner/veterinarian session and the active marker, then goes to Registry. If the other account token remains, fallback can immediately show that other account. Contributor authentication is not represented by the main navigation, and its token is not cleared by main-navigation logout. Sources: [MainNav.tsx:12](E:/Furever/frontend/src/components/MainNav.tsx:12), [MainNav.tsx:38](E:/Furever/frontend/src/components/MainNav.tsx:38).

**Limitation:** veterinarian login/logout happens on the same route and updates state only within that page. `MainNav` listens for cross-document `storage` events, which same-document storage writes do not dispatch, and the page does not send a custom session event. Its navigation can therefore remain stale until another navigation or rerender. Owner login navigates and consequently refreshes the shell. Many owner/veterinarian/follow storage reads are unguarded; unlike the theme and legacy provider, these paths can throw when storage is unavailable.

## 3. Page-by-page behavior

### 3.1 Registry — `/registry`

Sources: [RegistryPage.tsx:10](E:/Furever/frontend/src/pages/RegistryPage.tsx:10), [RegistryMatchPage.tsx:23](E:/Furever/frontend/src/pages/RegistryMatchPage.tsx:23).

**Visible structure.** A large pink hero contains the community-registry eyebrow, “Find a street dog,” explanatory text, Add a sighting action, and a decorative CSS sculpture: mint organic orb, lavender paw block, small yellow object. Below it are a search card, result area, and an identification section headed “Identify a street dog by photo.” The embedded identification module hides its own hero through CSS, so the user sees one main page heading rather than two visible hero blocks.

**Text search controls and state.** The labelled text input accepts registry code, name, or neighbourhood alias. Search submits `GET /registry/dogs?query=...`. A ref rejects overlapping requests; loading disables the input and submit button. An inline live loading status appears. Before searching, the empty state invites a search; after a zero-result search, it suggests checking the code or adding a sighting. Returned cards link to the passport and show code, display name or unnamed fallback, distinguishing marks or fallback, and aliases. No result thumbnails, map, filters, sorting, count, debounce, pagination, or browse-on-load request exists. Empty queries are not blocked client-side.

**Failure behavior.** Errors appear in an alert. Existing results are not cleared at search start or on failure, so an error can coexist with results from a previous query. The query/results are component state, not URL parameters or persisted state; leaving and returning loses them. Text-search matching semantics are server-dependent.

**Photo identification.** The shared picker accepts one camera/file image and shows a local square preview. Selecting another image clears old result/error. Identify dog validates presence, downsizes when applicable, posts multipart data to `/registry/match`, and displays a loading panel. It prevents duplicate in-flight requests and disables photo selection while searching. On success the result section receives programmatic focus and is also a polite live region.

**Result states and actions.** `candidates` maps to “Possible registry match”; `needs_confirmation` to “Needs a human check”; `new_or_uncertain` to “No safe match found.” It displays dog-detection percentage and the server message. Each candidate shows registry code, name, visual similarity percentage, Open passport, and an assistant link. Only the new/uncertain state offers Register as a new dog. Candidate reference-photo ID and the returned threshold are not displayed; there is no side-by-side candidate image, manual candidate confirmation operation, subject selection, or automatic merge.

**Claims versus implementation.** “We check the dog itself, not the background” and rejection of people/scenery/multiple prominent dogs are backend/model claims. The frontend sends a file and renders the response; it does not perform those classifications. Similarity is labelled as a suggestion and the disclaimer asks people to compare visible marks. Detection confidence and similarity are separate displayed values, not an ownership probability. A photo does not carry over automatically when the user chooses registration.

### 3.2 Street-dog sighting — `/report`

Source: [SightingCapturePage.tsx:11](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:11).

**Visual structure.** A wide rounded cream tray has the title “Register a street dog,” introductory text, a substantial dashed photo well on the left, and workflow/privacy/review controls on the right. The columns stack at 760px. A selected preview appears below the picker. This page can update an existing passport despite its registration-oriented heading.

**Inputs.** Photo; New dog / Existing dog radio choices; Registry code when existing; optional neighbourhood; approximate-location consent checkbox. Query parameters initialize workflow and code: either `workflow=existing` or any `code` selects the existing branch. Changing photo, workflow, code, neighbourhood, or location consent invalidates the prior review and save consent. The radios are controlled independently but lack a shared HTML `name`, so native radio-group arrow-key behavior is not established.

**Two-stage submission.** A ref prevents concurrent submits. Missing photo produces an alert. A connected first request sends `/registry/sightings` with `confirm=false`. An `existing_match` response shows the first candidate and a message; otherwise a `preview` response enables a review section. Review shows filename, dog-detection confidence (zero/missing uses “passed”), locally entered neighbourhood, and backend health summary. A second explicit consent checkbox must be checked before Confirm and save. The second request sends `confirm=true`; controls are disabled while submitting. A successful save shows registry code and links to passport and assistant. It does not navigate automatically or clear the selected file.

**Existing-passport detour limitation.** “Use this passport” links to the same `/report` component with new query parameters. Workflow/code state is initialized only by `useState`; there is no query-change synchronization. Moving to the suggested code without unmounting can therefore leave the previous workflow/code in place. Source: [SightingCapturePage.tsx:12](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:12), [SightingCapturePage.tsx:177](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:177).

**Privacy precision.** No GPS request occurs here. The payload includes the neighbourhood whenever nonempty, even if location consent is false; it also sends the consent boolean. Server enforcement determines whether the label is retained. Review displays the local neighbourhood rather than the returned `location_label`, so it can visually suggest sharing even when consent is off. “Original metadata is not retained” describes intended saved-copy handling; the frontend optimizer does not always rewrite the original file.

**Offline workflow.** A new sighting cannot first be reviewed offline. Only a sighting already reviewed during a connected session can be confirmed into the IndexedDB queue after connection loss. The queue stores a Blob, filename, workflow, code, neighbourhood, consent, generated ID, and timestamp. The report page flushes on mount and on `online`, processing sequentially until a request throws. The app has no global queue worker or service worker; leaving this page removes its online listener. A queued request that returns a nonthrowing advisory response is still removed, because the flush does not inspect response state. There is no queue viewer, edit/delete/cancel control, expiration, idempotency key, or persisted link to a resulting passport. Sources: [SightingCapturePage.tsx:63](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:63), [offlineQueue.ts:1](E:/Furever/frontend/src/lib/offlineQueue.ts:1).

**Recovery and limitations.** Messages provide preview/save/offline failure wording; a queue count is a status region. Successful queueing leaves the reviewed form available, allowing another confirmation to enqueue again. The first connected preview and later save both prepare/upload the image; there is no frontend preview token binding the two requests. Automatic queue retry depends on this page being mounted, not merely reconnection anywhere in the application.

### 3.3 Found-dog reporting — `/found-report`

Source: [FoundReportPage.tsx:10](E:/Furever/frontend/src/pages/FoundReportPage.tsx:10).

A pink hero says “Help reunite a dog safely.” The cream form has a shared photo picker, required general area, optional notes, a loading panel, and Submit found report. General area/notes use a two-column desktop grid; the photo spans both columns; mobile is one column. The submit handler checks photo presence, prepares it, and posts multipart data to `/found-reports` with `contact_preference=platform_relay`. There is no account requirement or location permission request.

The saved result shows “Possible lost-dog match,” “Needs human confirmation,” or “No safe match yet,” the server message, and a public reference code. It does not display candidate details or photographs, link to an owner/lost case, start a relay conversation, offer report editing/deletion, or provide a human confirmation workflow. Returned `photo_url` and `automatic_matching_is_advisory` are not used by rendering. Matching and private-contact nondisclosure are backend-dependent; the client does avoid collecting an owner phone/email here.

Only the submit button is disabled while busy; file/area/notes remain editable. Previous success is not cleared on new submission or input changes, so an old saved result may remain visible while a different report is edited or fails. Error is cleared after success, not at request start. There is no separate ref-based submission guard or offline queue.

### 3.4 Shared care passport — `/registry/dogs/:dogId`

Source: [RegistryProfilePage.tsx:17](E:/Furever/frontend/src/pages/RegistryProfilePage.tsx:17).

**Loading and hierarchy.** The page fetches the passport and care summary independently. Before the passport arrives it shows a live “Loading care passport” message and decorative skeleton. A profile error becomes an alert plus Back to registry. A summary error instead provides a safe fallback panel explaining contact unavailability and recommending a local vet/rescue for serious concerns. There is no dedicated retry button for these loads.

**Hero and facts.** Back link; pink hero with name/unnamed fallback, code and raw status; assistant link; Add sighting with existing code; Follow this dog. Facts show aliases, visible marks, sterilisation, vaccination. Returned breed guess, sex, estimated age, and medication collection are not surfaced in this facts section. There is no rename, alias editor, naming claim, correction request, merge, moderation queue, or audit-history control in the routed UI.

**Care action panel.** Server-provided heading/label/message/action and approximate last area appear. High priority uses `role=alert`. Conditional “Get help finding a vet” links to the assistant, where the locator is only available after a completed assessment. “Contact a rescue team” links to the sighting form; it does not call or message a rescue organization. Copy care summary uses Clipboard API, shows a temporary copied button label for 2.2 seconds, and provides manual-copy fallback text if unavailable. The fallback summary panel similarly calls a sighting link “Report to rescue team.” Source: [CareEscalationPanel.tsx:17](E:/Furever/frontend/src/components/CareEscalationPanel.tsx:17).

**Timeline.** All, Community, AI, Veterinary are ordinary pressed-state filter buttons. Community includes sightings and care events; AI includes health observations and assistant checks; Veterinary includes veterinary visits. Filtering is local over the received collection. Cards show title, localized date, source/verification badge, summary, optional concern status, and evidence-photo link. No sorting is performed client-side despite copy saying records are ordered by date. No pagination/load more control exists.

**Other sections.** Recent sightings show approximate area/withheld fallback, date, notes/community fallback, provenance. Reference photos are square cropped images with date and verification captions. Care history separately repeats veterinary visits, care events, and assistant-check urgency summaries, making it partially redundant with the combined timeline. Veterinary diagnosis wording is displayed if present; this does not mean the frontend verifies the diagnosis. Visible-health cards show present/absent reliable finding, sign, date, extent, urgency, evidence note/location, comparison state/confidence delta, before/after photos, verification, issue, and escalation status. Present observations expose Confirm observed, Dispute, Suggest vet contact. Resolve and escalate-rescue are in API types but have no rendered buttons. Individual model version, quality sufficiency, confidence, and possible explanations exist in the contract but are not all displayed.

**Review behavior.** Requests use the separate contributor token and send reviewer role `contributor`. Without that token the handler sets a sign-in message; it does not navigate to the contributor login or provide that link. A review updates only the observation array, not the care summary or combined timeline. Busy state disables controls only for the currently tracked observation; the single `reviewing` string does not independently track multiple concurrent observation reviews.

**Critical message-state defect.** `if (message) return ...` precedes the loaded-page render. The follow success handler sets a nonempty message; this replaces the entire passport with an alert/back screen. Consequently the newly created Manage tracking link in the normal hero cannot be seen after successful following. The same page-wide branch handles review errors and the unauthenticated review message. It has no dismiss action. Source: [RegistryProfilePage.tsx:41](E:/Furever/frontend/src/pages/RegistryProfilePage.tsx:41).

**Follow persistence limitation.** Initial “following” state is only the existence of `furever-follow-${dogId}`. A successful follow stores the token and constructs a management URL in component state. On reload the token prevents another follow, but the URL is not reconstructed, so no management link appears. The management page does not remove this marker when revoking. The local following flag can therefore remain stale after revocation. A storage failure after server creation can also turn a successful server operation into an apparent frontend error.

### 3.5 Passwordless follow management — `/registry/follows/:trackingToken`

Source: [RegistryFollowPage.tsx:7](E:/Furever/frontend/src/pages/RegistryFollowPage.tsx:7).

The page loads one follow using the URL token. Initial loading has a polite status and skeleton. Failure without data shows an alert and Registry link. A loaded cream card contains back-to-dog link, dog name/code, explanation that it does not sign into a pet account, Pause care updates / Enable care updates, and Stop tracking. Updating calls PATCH and changes the local preference from the response. Busy disables both buttons but does not show the shared loading panel or a long-wait message.

Stop tracking uses a native irreversible-action confirmation, DELETEs the link, clears loaded follow data, and renders a successful revoked-link screen with a Registry link. There is no copy-link control, follow inbox, notification list, or evidence of actual notification delivery. The `revoked` response field is declared but not used to decide the loaded UI. Token changes do not explicitly clear previous page state or cancel prior requests, so same-component navigation can retain previous data transiently. Revocation does not clear the dog-specific local marker used by the passport.

### 3.6 Account choice — `/login`

Source: [SignInPage.tsx:3](E:/Furever/frontend/src/pages/SignInPage.tsx:3).

A centered cream auth card shows “Sign in,” two linked choice cards (Pet Dog account → `/owner-login`; Veterinarian account → `/veterinarian-portal`), a public-flow/no-account explanation, and Back to Registry. It has no form, state, asynchronous work, or automatic redirect for existing sessions. Choice cards are two columns on desktop and stack at 760px within an approximately 32rem-wide card. The legacy contributor-review route is not offered here.

### 3.7 Owner credentials — `/owner-login`

Source: [OwnerLoginPage.tsx:10](E:/Furever/frontend/src/pages/OwnerLoginPage.tsx:10).

A compact auth card alternates login and registration. Both use required login (minimum three characters) and password (minimum eight) with correct username/current/new-password autocomplete. Registration adds optional owner name. The handler trims login/name, calls `/owners/login` or `/owners/register`, stores owner token plus active-account marker, and navigates to My Dogs. API errors use an alert; the immediate loading panel explains account preparation and changes wording by mode. Submit disables while busy.

There is no password visibility toggle, reset/recovery, verification flow, terms/privacy agreement, maximum input length, or already-signed-in redirect. The mode-switch button and fields remain editable while a request is busy; no independent in-flight ref exists. A storage write error is caught as a generic account-request failure even if server login succeeded. Registration returns private dogs but this page discards them and the destination loads again. There is no explicit Back link in the card; global navigation remains available.

### 3.8 Contributor-review credentials — `/contributor-login`

Source: [LoginPage.tsx:11](E:/Furever/frontend/src/pages/LoginPage.tsx:11).

This legacy sign-in page uses the shared contributor auth context and `/dogs/login`, not owner auth. Authenticated contributor users immediately redirect to Registry. Login ID/password require three/eight characters, carry autocomplete, and submit with busy/error/loading feedback. The page explains sign-in is for confirming, disputing, or escalating shared health observations. Back to registry is provided. It does not implement contributor registration or password recovery and is not linked by the main sign-in choice screen.

It uses `useTheme` and `StarBorder`, computing a gold/brown-or-white decoration color. The active clay stylesheet hides the star ring and restyles its button pink; an animated border is therefore not visible on this routed page. The theme hook reads/persists theme, but no toggle is rendered.

### 3.9 Pet list and creation — `/my-dogs`

Source: [MyDogsPage.tsx:11](E:/Furever/frontend/src/pages/MyDogsPage.tsx:11).

**Access/loading.** Missing local owner token redirects to `/login`, the chooser. With a token it fetches `/owners/private-dogs`; a cancellation flag protects the initial response after unmount. Failure shows a message but does not clear invalid credentials or redirect. An immediate loading panel appears, while an empty list can also display “You have no pet profiles yet” before loading finishes.

**Layout.** The generic pink Registry-style hero says My Dogs and includes Registry/Sign out. There is no pet-card portrait. An always-open Add a pet card precedes the pet list. The add form uses a three-track desktop grid with wide text/photo rows; it becomes one column only at 520px, so intermediate widths deserve live inspection.

**Creation fields.** Required pet name; optional birthday, breed/mix text, sex text, weight (number, minimum zero, step 0.1), allergies, medical details, first photo. Unknowns can remain blank. There is no structured breed taxonomy, sex vocabulary, future-birthday check, profile-sharing choice, or creation-time breed-confirmation step. First photo uses a native `image/*` camera/file input, not the shared preview picker; there is no preview/retake display for that initial photo.

**Creation sequence.** It creates the dog first; optionally prepares and saves the first photo, uploads it separately to generic analysis, subscribes to completion, fetches the result, and attaches the analysis to the saved photo. Only after the whole sequence succeeds does it append the dog to the local list and clear form state. The loading text is generic profile/first-photo saving; stage updates are ignored here. No atomic rollback exists: if photo upload/analysis/provenance saving fails after profile creation, the real pet may exist server-side but be absent from the current list, and retrying Create can create another profile. Analysis SSE has no page-level cancellation/deadline here. File state clears but the native file input is not explicitly reset.

**Cards and actions.** Each pet shows name, breed fallback, optional birth date, Open pet profile, Ask AI Assistant with `privateDogId`, and Archive. Archive uses native confirmation, DELETEs the selected pet, and removes its card. It has no dedicated busy disable, undo, archived list, or restore action. Sign out clears owner token and active marker, causing redirect to the chooser. No caregiver invitation/member-management UI exists despite private sharing being mentioned elsewhere.

### 3.10 Private pet portfolio — `/my-dogs/:dogId`

Source: [PrivateDogPage.tsx:36](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:36).

**Initial state and data.** The page reads owner token and pet ID, loads the passport, copies dog fields into edit state, and initializes timeline. It separately loads veterinary records, owner-only veterinarian grants, paginated moods, and lost cases. Mood-load rejection has no local catch on its detached promise. Lost-case failure is silently converted to an empty array. Veterinary/grant failures become top-of-page action messages. The shared initial loader waits for the passport and the chained lost-case request, not every secondary request. Missing token redirects to chooser. A fatal `error` replaces the page with Pet profile unavailable, reload-based Try again, and Back to My Dogs.

**Hero.** Pink-to-lavender gradient, very large pet name, privacy copy, breed/birthday pills, primary image on the right, Replace photo button. Primary is the flagged photo, otherwise the first. On phones up to 520px the image is visually reordered before identity text. Replace photo merely focuses the hidden file input; it does not open the camera/file picker or immediately replace a saved photo. Uploaded alternatives must be made primary via their own action. The hero shadow references undefined `--dp-shadow-soft`, so that declaration cannot supply the intended shadow. Sources: [PrivateDogPage.tsx:279](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:279), [clay.css:261](E:/Furever/frontend/src/styles/clay.css:261).

**Details display/edit.** Birthday, breed, sex, weight, allergies, medical details are display-first tiles; Edit details switches CSS visibility using `data-editing`, and an editor supports name plus those fields, Save pet details, and Cancel. Cancel restores saved dog values. Save PATCHes the dog and closes edit mode. There is no save busy state, duplicate-submit guard, success message, focus transfer, or navigation-away protection. Blank optional values become `undefined` and disappear from JSON, so the client does not explicitly request clearing a previously saved optional field. The visible summary uses local form variables; the hero uses `dog`. This split can yield differing values after certain mutations. Save failure sets fatal `error`, hiding the form rather than presenting an inline recoverable validation error. Sources: [PrivateDogPage.tsx:147](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:147), [PrivateDogPage.tsx:280](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:280).

**Photos, identity confirmation, and analysis.** A shared picker shows a local preview. Save and analyze prepares the image, POSTs a private identity check, and pauses if `needs_confirmation`. The alert states comparison can be wrong and offers Yes, upload it / Cancel. Confirmation saves with `identity_confirmed=true`; cancellation clears pending confirmation. Other check states proceed. After saving privately, the same prepared bytes go to the generic `/analysis` endpoint without an owner Authorization header, and progress arrives through unauthenticated EventSource identified by analysis ID. The completed result is fetched and saved into the private photo record. Private provenance/access enforcement of that generic analysis session is outside this frontend audit.

Stage labels are shown during analysis; a status message acknowledges private save before analysis. The normal upload button disables during upload/analysis/identity confirmation, but `PhotoCapture` itself is not passed `disabled`, so another selection can change while the old operation runs. There is no effect cleanup for the analysis subscription on leaving or changing pet. On completion the page refreshes `passport` but not its separate `timeline`, leaving new photo/AI timeline entries stale until another refresh path/reload. On stream failure it attempts to record failed analysis without a catch. On result-fetch failure it changes internal analysis stage but offers no dedicated retry/reanalyze action.

Latest AI output displays only breed clue, coat pattern/length, and breed decision with an advisory disclaimer. Full packet warnings, image quality, pose/posture, alternatives, probabilities, model/schema versions, and other provenance are not presented in that result panel, despite broader explanatory copy. Breed IDs/decisions may retain machine-style underscores. Owner confirmation is a free text field; blank saves null/uncertain, text saves a separate breed decision for that photo. It is available only for the current in-memory analysis/photo ID. Refreshing the passport after confirmation does not update `dog` or the profile edit variables; no profile-level breed synchronization is performed by this frontend.

**Gallery.** Private images are fetched using bearer-authenticated raw `fetch`, turned into object URLs, and rendered as 4:3 cropped cards. Cards show primary status, analysis state, identity state (reference, consistent, confirmed-after-warning, unavailable), AI breed, owner-confirmed breed, and Use as primary for nonprimary photos. There is no delete, full-size/lightbox, download, reorder, retry-image, or per-photo historical packet viewer. Raw photo fetch bypasses shared timeout/retry/error handling and its `Promise.all` lacks a catch; a failed/non-OK image can remain “Loading private photo…” indefinitely. URL cleanup exists, but a late fetch after cleanup can create an unreclaimed URL. The confirmation state is not explicitly cleared after confirmed upload, so a warning can remain until a new selection/cancel resets it. Sources: [PrivateDogPage.tsx:117](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:117), [PrivateDogPage.tsx:159](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:159), [PrivateDogPage.tsx:282](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:282).

**Recent timeline and care event.** The section contains an event-type input defaulting to Care note, required summary textarea, Add care event, and All/Photos/Care/AI/Mood/Veterinary pressed filters. The page filters the fetched timeline then displays three entries; this is three newest matching records if the API returned sorted data, not necessarily the global three newest. Cards preserve localized time, summary, source, verification, visibility, optional author, and an inline private photo when loaded. Add care event sends type/summary with no user-selected occurrence time, refreshes passport and timeline, clears summary, and reports success. There is no edit/delete. Full-timeline link appears when filtered results exceed three or the initial API page says more exists. Sources: [PrivateDogPage.tsx:138](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:138), [PrivateDogPage.tsx:270](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:270), [PrivateDogPage.tsx:283](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:283).

**Veterinary care.** Records distinguish Owner visit summary from Veterinary report and show original text, optional treatment/follow-up, visit date/time, author role/name, source, verification. Only `permissions.is_owner` reveals owner visit submission and veterinarian grants. Invited caregivers get explanatory read-only wording for those actions. Vet visit completed asks explicit local date/time, original account of what the veterinarian said, optional treatment/medication, optional follow-up; text limits are 5000/3000/3000. Saving converts time to ISO, refreshes records and timeline, clears text, and explicitly labels success as owner-entered/unverified. Grant access uses an existing veterinarian login ID; the local list shows full name, ID, grant date, Remove access, and a portal link. Remove access has no confirmation dialog. No record editing, professional verification process, document attachment, or grant-expiry control is rendered. Sources: [PrivateDogPage.tsx:242](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:242), [PrivateDogPage.tsx:284](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:284).

**Mood tracking.** Explicit observed date/time, one of Happy/Playful, Calm/Relaxed, Normal, Anxious/Stressed, Low Energy, Uncomfortable, and optional 500-character note. Default is Normal and local current time. Saving sends ISO time, fetches first mood page and passport, refreshes timeline, clears note, and reports a status. History shows time/date-only precision, label, note, source, verification; Load more uses returned next offset, 100 per API page. There is no mood edit/delete. Chart uses only loaded entries, sorted by time, six category rows, individual dots, endpoint dates, title/description, and a textual total/category count. It correctly avoids a clinical numeric score and does not infer mood from photographs. Date-only entries receive special noon handling in text history, but chart parsing uses `Date.parse(entry_at)`, so chart endpoint dates can shift by timezone. Chart minimum width is 30rem within an overflow-x container, meaning local horizontal scrolling is intentional on phones. Source: [PrivateDogPage.tsx:13](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:13), [PrivateDogPage.tsx:219](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:219), [PrivateDogPage.tsx:303](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:303).

**Reminders.** Required title and due datetime; Add reminder; full-row checkbox entries showing title, due or completed time, Open/Done pill. Completed entries gain pale green background and strike-through. Ticking supports completion and reopening, PATCHes, and reloads passport. State changes are server-confirmed rather than optimistic. A shared actionBusy guard prevents parallel record actions, but reminder submit/checkboxes are not visually disabled, so attempts during another action are silently ignored. Title uses placeholder instead of an explicit label; datetime has no accessible label. There is no scheduling delivery, notification permission, push/email/SMS, repeating reminder, edit/delete, due sorting/grouping, overdue display, or notification tray in the source. Completion refreshes passport but not separate timeline state, so corresponding timeline entries can remain stale. Sources: [PrivateDogPage.tsx:271](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:271), [PrivateDogPage.tsx:304](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:304).

**Assistant entry.** A lavender card below reminders says it can use this selected pet’s saved medical details and recent private records and links to `/triage?privateDogId=...`. It is a route entry, not an embedded chat or general-purpose message composer. Context construction and actual history saving occur server-side. Source: [PrivateDogPage.tsx:305](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:305).

**Lost dog.** Initially compact Dog missing / Manage alert toggle. An active/paused case gives collapsed status and area. Expanded details show all fetched cases with status, general area, relay method. Active cases alone get Pause and Mark recovered buttons. When no active/paused case exists, the publication form asks required public markings, required general area, optional expiry datetime and publishes with `platform_relay`. There is no photo selector, public-name input, map, public lost-alert page, owner notification inbox, candidate inspection, relay conversation, edit-alert details, or human match-confirmation UI. Paused cases have no Resume or Mark recovered controls, yet block creation of another alert; pausing is a frontend dead end. No owner-only conditional wraps this lost section, unlike veterinary grants: any server restriction is enforced by the API. Fields lack explicit labels, disclosure lacks `aria-expanded`/`aria-controls`, and buttons are not visually disabled during shared action busy. Copy says nothing in the private profile is published to the street-dog registry; the separate limited lost-alert publication should still be understood as a deliberate outward action. Source: [PrivateDogPage.tsx:273](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:273), [PrivateDogPage.tsx:306](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:306).

**Shared state limitations.** Many record operations share one busy flag/message at the top, remote from their section. Profile save uses a separate fatal error. Photo/primary/breed/reminder operations refresh different subsets of dog/passport/timeline state. Route-ID changes do not reset loading, previous records, edit state, pending photo, moods, grants, or errors before a new load. Initial request cancellation protects some responses but mutation/SSE callbacks lack equivalent pet-generation checks. Normal back-to-list navigation unmounts the page, but same-component pet-ID navigation can transiently retain the old pet’s data or receive late updates. This is a frontend state risk, not evidence of a server authorization bypass.

### 3.11 Full private timeline — `/my-dogs/:dogId/timeline`

Source: [PrivateDogTimelinePage.tsx:28](E:/Furever/frontend/src/pages/PrivateDogTimelinePage.tsx:28).

Missing owner token redirects to chooser. Initial data comes from the passport, which supplies pet name, first timeline collection, and has-more state. Loading is an immediate explanatory panel. The page has a back-to-pet link, a large pink hero with pet-name timeline heading, cream timeline section, All/Photos/Care/AI/Mood/Veterinary pressed-state filters, entry cards, empty-filter/empty-history text, and Load more when available.

Care includes care events and medication; AI includes `ai_*` plus assistant checks; Veterinary includes visits, reports, owner summaries. Filtering is client-side over loaded entries, not a server query across the entire history. Pagination requests offset equal to current array length with limit 50, appends results, and uses `has_more`; the API's `next_offset` is not used here. Cards show title, localized date/time (special date-only noon handling), summary, optional author, source, verification, visibility. Unlike recent profile timeline, the full page does not render photo thumbnails even when `photo_id`/`photo_url` exists.

A load-more failure sets `error`, and the top-level error return then replaces the entire loaded history with an error/back screen, hiding the inline retry context. Only the load-more button changes to Loading more; it does not use the long-wait panel. There is no timeline search/date range, jump to record, detail page, export, deletion, or persistent filter. Route-ID changes do not explicitly reset prior loading/error/data.

### 3.12 Veterinarian portal — `/veterinarian-portal`

Source: [PrivateVeterinarianPage.tsx:10](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:10).

**Signed-out flow.** The page header explains owner-granted access. A cream card switches Sign in / Create veterinarian account. Login ID is required, 3–64 characters; password 8–128. Registration adds required full name (160 max), optional clinic (160), optional professional registration ID (120), and explicit identity-unverified wording. Authentication POSTs to `/private-veterinarians/login` or register and stores token, returned session JSON, active account marker. It stays on this URL and shows success. Submit uses Please wait, but there is no shared loading panel during authentication and the mode toggle remains available.

**Workspace load.** A stored token triggers granted-pet loading and an explanatory loading panel. Once pets arrive, the loader stops before their records/history finish. All veterinary-record and assistant-history loads are combined in one nested `Promise.all`; one failure prevents the combined result maps being installed. During that gap, pet cards can say there are no records/checks despite data still loading. A failure of the pets request clears token/session even when caused by connectivity. No per-pet loading, refresh, retry, pagination, or polling exists.

**Session and empty state.** Shows full name and identity verification status, Sign out. With no pets it asks owners to grant access using this veterinarian's login ID. Cached session supplies display information; no dedicated “me” refresh exists. Only pet ID/name/grant date are available in granted-pet cards; no pet portrait or complete profile summary is shown.

**Per-pet content.** Private veterinary history shows record type, original text, treatment, follow-up, visit time, author, source, verification. AI assistant history shows urgency, reported signs, urgent signs, possible explanations explicitly not diagnoses, next steps, monitoring, time/source/verification; private free-text notes are not present in this contract/UI. A report form asks visit datetime, required 5000-character summary, optional 3000-character treatment and follow-up; save converts to ISO, POSTs report, reloads that pet’s records, clears draft text, and reports that it saved to the private timeline.

**Significant draft-state limitation.** `visitAt`, `summary`, `treatment`, and `followUp` are single shared state values reused in every pet's form. Typing for one pet populates all forms; clicking another pet's Save submits the same draft to that other pet. The UI guard allows only one report request at a time, but only the active pet button is disabled, so other buttons look available yet handlers return. This creates a concrete wrong-pet entry risk. Use of React keys on cards does not isolate the shared state. Sources: [PrivateVeterinarianPage.tsx:22](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:22), [PrivateVeterinarianPage.tsx:56](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:56).

**Other limitations.** No professional verification process, attachment, report edit/delete, selected-pet detail route, patient search, assistant-history pagination, or real-time revoke notice is implemented. Local sign out clears cached pets/records. Some terminal output appeared misencoded, but direct UTF-8 inspection confirmed normal ellipsis/middle-dot characters in this source; a mojibake defect is not established.

### 3.13 Care assistant — `/triage` and `/registry/dogs/:dogId/chat`

Sources: [TriagePage.tsx:26](E:/Furever/frontend/src/pages/TriagePage.tsx:26), [useTriage.ts:24](E:/Furever/frontend/src/hooks/useTriage.ts:24), [triageApi.ts:89](E:/Furever/frontend/src/lib/triageApi.ts:89).

**Context selection.** Path dog ID indicates registry context. Query can supply private pet ID, lost code, or found code. The inner conversation is keyed by the first available context identifier, so changing that key resets conversation state and protects ordinary pet switches better than the profile page. Private context reads owner token; otherwise contributor context token may be used. A private query with no owner token can fall back to a contributor token, with server rejection/authorization deciding the result. There is no frontend login guard or fetch that confirms/displays the private pet’s name in assistant setup. Setup text says selected pet, but the UI primarily shows a generic Care assistant heading. If several context parameters coexist, several are sent to the backend even though one controls React key/copy precedence.

**State machine.** `setup` → emergency `screen` → open-text `describe` → one-at-a-time `conversation` → `complete`, driven by backend response. The hook has an in-flight ref and generation counter for reset/unmount; late responses after reset are ignored. Requests set `busy`, clear error, and retain current phase on failure. An `error` phase is declared and rendered but never set by the hook’s catch, so normal failures use inline alerts and retry the same step. There is no streaming text, stored local session ID, session resume on reload, transcript, back/edit answer, or save draft. Although `getSession` exists in the API module, the page never calls it.

**Setup.** Age select: Not sure, Puppy under one year, Adult, Senior. Pregnant/recently whelped checkbox. Start; Back to care passport for registry context, otherwise Back to registry. Controls disable while busy and immediate loading explains work. Private context does not get a Back to this pet link; both setup and final result return to Registry. Breed/profile context is not shown or editable here.

**Emergency screen.** Server prompt, labelled symptom checkboxes with lay descriptions, optional own-words note, Continue, and AI-not-veterinarian disclaimer. Any number including zero can be selected. Note is submitted with selected IDs. Copy asserts note symptoms and urgent signs are interpreted like checkboxes; actual extraction/deterministic screening is server behavior. The frontend itself does not screen symptom content locally or show an emergency warning before a response returns.

**Describe step.** Autofocused free text, optional onset, duration, severity trend (not sure / better / same / worse), Continue, disclaimer. All may be blank; this is a skippable stage, not a general chat composer. The main textarea is wrapped in a label with no visible label text, `aria-label`, or label association to the prompt, so its accessible name is missing. Autofocus is not paired with an explicit announcement of the new question.

**Question step.** Server prompt as heading; sticky urgency badge; Yes, No, Not sure/skip chips; optional explanatory textarea. Clicking a chip submits boolean/null plus current free text. The first question option's symptom ID is assumed; a malformed empty-options response can fail at the non-null access. The free-text field is after the chips, so users must type before choosing an answer to include it. No chat bubbles/history or answer revision exists. Busy disables controls and shows a live processing panel.

**Result.** Urgency badge with icon/text: Emergency—go now; Urgent—within 24 hours; Book a routine appointment; Monitor at home. If red flags exist, an emergency paragraph appears, without enumerating their IDs on this page. Then recommended steps; embedded vet finder; optional possible explanations/supporting observations; what to monitor; optional breed-linked context; backend disclaimer; Start a new conversation; back link. Recommendations/urgency/explanations are rendered from the response; source alone does not demonstrate clinical safety, a trained health checkpoint, or guaranteed history persistence. The health predictor's repository abstention rule remains a separate backend/data constraint; this UI must not be treated as evidence of approved health metrics.

**Visual/layout difference.** Registry chat uses padded, centered `.registry-page`. Anonymous/private/lost/found assistant uses `.page`, whose padding is reset to zero by redesign CSS on the assumption an `.app-main` shell supplies padding. The current App has no `.app-main`. Those assistant variants therefore lack the same outer width/padding container as registry chat. This is a concrete source layout inconsistency requiring live viewport assessment.

### 3.14 Embedded veterinarian finder and clinic results

Sources: [TriagePage.tsx:571](E:/Furever/frontend/src/pages/TriagePage.tsx:571), [useVetLocator.ts:22](E:/Furever/frontend/src/hooks/useVetLocator.ts:22), [ClinicList.tsx:8](E:/Furever/frontend/src/components/ClinicList.tsx:8), [vetApi.ts:34](E:/Furever/frontend/src/lib/vetApi.ts:34).

This is a result-screen module, not a standalone route. Idle offers Use my location or Enter an address instead, with explanatory OpenStreetMap/approximate-location copy. Geolocation is only requested after a click, with a ten-second timeout. Coordinates are rounded to three decimals before POST `/vet/clinics`; the approximation varies with latitude. Manual text POSTs to `/vet/geocode`, then the result coordinates are rounded and searched. Emergency results set `emergency_only=true`.

The manual field has placeholder-only naming, no visible label/`aria-label`, and no form-based Enter submit. Locating/searching replaces controls with “Looking for nearby vets…” rather than shared live/long-wait loading. Error exposes Try again/reset; successful results show clinics, searched radius, backend attribution, and Search again. No user-selected radius, embedded map, appointment booking, rescue directory, or live availability verification exists.

Clinic cards show name, emergency badge, address when present, distance in metres or kilometres, open/closed/hours-vary text, optional Call (`tel:`), Directions, optional Website. External links open a new tab with `rel=noreferrer`. Empty results explicitly mention map coverage and link to Google Maps veterinary search. Returned website/directions URLs are used directly; sanitization/trust policy is backend-dependent. The statement that precise locations are never stored/shared for anything else is not established by rounding alone or by this frontend audit.

## 4. Shared component and hook coverage

The following inventory distinguishes active components from source that exists without a mounted current workflow.

| Module | Actual responsibility / reachability | Important detail |
| --- | --- | --- |
| [AuthProvider.tsx](E:/Furever/frontend/src/components/AuthProvider.tsx) | Active root contributor context | Guarded localStorage; dog-token revalidation; independent of owner/vet |
| [MainNav.tsx](E:/Furever/frontend/src/components/MainNav.tsx) | Active global header | Account detection, links, mobile popover, local logout |
| [OfflineBanner.tsx](E:/Furever/frontend/src/components/OfflineBanner.tsx) | Active root network-status banner | Uses navigator online events; claims broader offline availability than code establishes |
| [LoadingStatus.tsx](E:/Furever/frontend/src/components/LoadingStatus.tsx) | Active many operations | Immediate indeterminate dots/track; eight-second long-wait copy; panel/inline variants |
| [PhotoCapture.tsx](E:/Furever/frontend/src/components/PhotoCapture.tsx) | Active match/sighting/found/private-photo intake | Single hidden native input, capture hint, local object-URL preview, selectable replacement |
| [CareEscalationPanel.tsx](E:/Furever/frontend/src/components/CareEscalationPanel.tsx) | Active registry passport | Priority alert, route links, clipboard summary |
| [UrgencyBadge.tsx](E:/Furever/frontend/src/components/UrgencyBadge.tsx) | Active assistant | Four labelled icon states; optional sticky positioning |
| [ClinicList.tsx](E:/Furever/frontend/src/components/ClinicList.tsx) | Active assistant result | Conditional call/directions/site controls, sparse-map empty state |
| [StarBorder.tsx](E:/Furever/frontend/src/components/StarBorder.tsx) | Used by contributor login | Native button with decorative ring; clay CSS hides ring |
| [ThemeToggle.tsx](E:/Furever/frontend/src/components/ThemeToggle.tsx) | Not imported by routed UI | Moon/sun native button with accessible next-mode label; existing code does not mean toggle is visible |
| [ClickPaw.tsx](E:/Furever/frontend/src/components/ClickPaw.tsx) | Not mounted | Global pointerdown prints if used; 26px, 500ms, randomized rotation, reduced-motion guard, removal cleanup |
| [Strands.tsx](E:/Furever/frontend/src/components/Strands.tsx) | Not mounted | Decorative canvas sine strands if used; 22 default, theme colors, device-pixel scaling, animation frame/resize cleanup, static reduced-motion frame |
| [RegistryJourney.tsx](E:/Furever/frontend/src/components/RegistryJourney.tsx) | Not mounted | Find/Identify/Register/Care passport step nav; Identify target now redirects; not a visible wizard |
| [VisitForm.tsx](E:/Furever/frontend/src/components/VisitForm.tsx) | Not mounted | Legacy comprehensive optional veterinary visit form; not the active private summary form |
| [VetLinkSection.tsx](E:/Furever/frontend/src/components/VetLinkSection.tsx) | Not mounted | Legacy search/create/link normalized veterinarian; its view-profile target redirects under current routing |

`PhotoCapture` accepts JPEG/PNG/WebP/HEIC and hints rear camera through `capture=environment`. This is a browser/device hint, not a custom live camera, guaranteed chooser choice, or dedicated camera capture API. It has no drag/drop, crop/rotate, multiple selection, remove control, client size/type validation beyond `accept`, or image-decode error UI. Object URLs are revoked on change/unmount. Preview is square and `object-fit:cover`, so it can conceal frame edges relevant to evaluating evidence. Source: [PhotoCapture.tsx:14](E:/Furever/frontend/src/components/PhotoCapture.tsx:14).

`LoadingStatus` has a stale “Delayed” comment but immediately renders while active. It mounts a status live region with hidden animated dots and decorative moving track. At eight seconds it adds “Still working” and asks to keep the page open/try again if it does not finish. It is not a percent-complete display, cancel operation, watchdog, retry button, or proof of progress. It is not used on every asynchronous operation. Source: [LoadingStatus.tsx:14](E:/Furever/frontend/src/components/LoadingStatus.tsx:14).

`VisitForm`, if mounted, supports veterinarian/clinic/contact/registration, visit datetime, reason, symptoms, veterinarian-confirmed-diagnosis wording, examination, tests, treatment, medication instructions, follow-up, and follow-up date. All are optional; blanks become null. The initial values are captured once, datetime is sliced without timezone conversion, busy disables action buttons but not fields, and thrown callback errors show an alert. These are available code capabilities, not live routes. Source: [VisitForm.tsx:20](E:/Furever/frontend/src/components/VisitForm.tsx:20).

`VetLinkSection`, if mounted, uses the legacy contributor token, searches by supplied registration ID/name, supports manual creation with name/clinic/registration, then links the visit. Existing linkage opens `/veterinarians/:id`, which current routing redirects away. It has no implicit name-based merge. Search input is placeholder-only; some candidate link actions are not busy-disabled. Source: [VetLinkSection.tsx:38](E:/Furever/frontend/src/components/VetLinkSection.tsx:38).

All five hooks were read:

- [useAuth.ts](E:/Furever/frontend/src/hooks/useAuth.ts): context interface plus provider-required accessor; no independent request logic.
- [useTheme.ts](E:/Furever/frontend/src/hooks/useTheme.ts): guarded `ivp-theme` persistence, light default even with OS dark preference, sets root attribute; only contributor page currently invokes it.
- [useSectionReveals.ts](E:/Furever/frontend/src/hooks/useSectionReveals.ts): pathname-scoped intersection/mutation observers for selected substantial registry/capture/auth sections; adds a one-shot settle class; does not hide content initially; skips currently focused sections and reduced-motion users.
- [useTriage.ts](E:/Furever/frontend/src/hooks/useTriage.ts): guided request state, duplicate guard, generation reset, error retention on current step; does not persist or resume conversations.
- [useVetLocator.ts](E:/Furever/frontend/src/hooks/useVetLocator.ts): idle/locating/searching/results/error phases, click-triggered geolocation/manual fallback, rounding, reset; no cancellation/generation check on unmount or competing searches.

## 5. API, persistence, image preparation, and unused service modules

### 5.1 Shared request behavior

Source: [api.ts:195](E:/Furever/frontend/src/lib/api.ts:195).

All shared requests are relative to `/api`; Vite development proxies that prefix to `http://127.0.0.1:8000` and strips it. The production build still needs hosting rules for `/api` and BrowserRouter deep-link fallback; Vite dev configuration is not production routing. No frontend environment-specific base URL is exposed here. Source: [vite.config.ts](E:/Furever/frontend/vite.config.ts).

GET/HEAD get up to two attempts, ten seconds each, with 250ms delay on network error or first 502/503/504. Mutations get one attempt and a fifteen-second timeout. Fetch exceptions become offline/backend-unavailable wording. A structured backend `detail.message` wins; otherwise gateway errors, 5xx, and analysis/nonanalysis 404 have mapped messages. Other malformed/string/list validation responses fall back to “That photo could not be sent for analysis,” which is misleading for login, grants, reminders, and other nonphoto requests. There is no dedicated generic frontend unauthorized/conflict/rate-limit branch unless the backend returns its expected message shape.

The request helper replaces any passed signal with its own controller. Timeout is cleared when response headers arrive, before `response.json()` completes; it is not a complete response-body deadline. JSON is type-asserted rather than runtime schema-validated. No common auth interceptor, token refresh, request deduplication, persistent cache, optimistic cache invalidation, or offline read store exists. A timed-out mutation may have succeeded server-side; the client has no idempotency key or reconciliation step before user retry.

### 5.2 Image processing and analysis stream

Source: [downscale.ts:12](E:/Furever/frontend/src/lib/downscale.ts:12).

`prepareForUpload` returns originals below one million bytes. For larger files it decodes with `createImageBitmap`; originals with long edge at most 2048 remain untouched. Larger decoded images become 2048px-long-edge JPEG at quality 0.92 with a `.jpg` filename. Unsupported formats/canvas/decode failures silently return the original. It never rejects for file content, size, or metadata. Consequently frontend preparation is a best-effort upload optimization, not universal metadata stripping; IndexedDB may retain original bytes and metadata. Saved-copy cleaning is a backend-dependent guarantee. HEIC browser preview/decode support varies and this code provides no conversion-specific UI.

`subscribeToProgress` uses EventSource `/analysis/:id/progress`, parses progress/completion JSON, closes on complete/error, and returns unsubscribe. There is no bearer header, heartbeat deadline, fallback polling, retry/resume, or automatic reconnect after error because it immediately closes. Malformed progress is ignored; malformed completion defaults to complete. Sources: [api.ts:405](E:/Furever/frontend/src/lib/api.ts:405), [MyDogsPage.tsx:48](E:/Furever/frontend/src/pages/MyDogsPage.tsx:48), [PrivateDogPage.tsx:179](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:179).

### 5.3 Complete library inventory

| Module | Implemented contract / current use |
| --- | --- |
| [api.ts](E:/Furever/frontend/src/lib/api.ts) | Core request/error helper; analysis upload/result/delete/overlay/subject; health/stages; registry search/profile/summary/follow/review; progress SSE. Health/stages/delete/overlay/chooseSubject are not exposed by current routed UI. |
| [ownersApi.ts](E:/Furever/frontend/src/lib/ownersApi.ts) | Active owner login/register; pet list/create/PATCH/archive; private photo identity check/upload/primary/analysis/breed; passport/timeline/moods; veterinarian grants/records; care events/reminders; lost cases. Explicit bearer and pet ID on private requests. Timeline limit 50, moods 100. |
| [privateVeterinariansApi.ts](E:/Furever/frontend/src/lib/privateVeterinariansApi.ts) | Active vet credentials, granted pets, records, assistant history, report POST. Separate API domain/token. |
| [triageApi.ts](E:/Furever/frontend/src/lib/triageApi.ts) | Active session creation/screen/describe/answer; optional token/context; GET session exists but is unused by page. Mock verification union/default remains in client, without a visible mock selector. |
| [vetApi.ts](E:/Furever/frontend/src/lib/vetApi.ts) | Active POST geocode and clinic search; coordinates stay out of these frontend request URLs. |
| [downscale.ts](E:/Furever/frontend/src/lib/downscale.ts) | Active best-effort image resizing with original fallback. |
| [offlineQueue.ts](E:/Furever/frontend/src/lib/offlineQueue.ts) | Active report-page-only IndexedDB queue, no background service. |
| [dogsApi.ts](E:/Furever/frontend/src/lib/dogsApi.ts) | Active legacy contributor login/me; legacy dog registration/PATCH available through provider but no current editor/registration page. Its nullable profile-update contract differs from owner form omission behavior. |
| [moodsApi.ts](E:/Furever/frontend/src/lib/moodsApi.ts) | Mood vocabulary/labels actively reused by private profile; legacy `/moods` list and `/moods/today` daily PUT and local-date helper have no current page consumer. Current private moods use ownersApi with explicit datetime. |
| [assessmentsApi.ts](E:/Furever/frontend/src/lib/assessmentsApi.ts) | Legacy read-only `/assessments` list/detail including onset/duration/notes/provenance; not imported by routed pages. No dedicated assessment-history page exists. |
| [extractionsApi.ts](E:/Furever/frontend/src/lib/extractionsApi.ts) | Legacy scan OCR-to-structured extraction, get/update/confirm/cancel; uncertain fields, patient mismatch, visit/medication fields in types. Not mounted into a scanning/review workflow; `/scans/*` redirects. |
| [visitsApi.ts](E:/Furever/frontend/src/lib/visitsApi.ts) | Legacy visit CRUD/link/upload-document and authenticated blob download. Only referenced by unmounted VetLinkSection; current private records use separate APIs. Download raw fetch has no shared timeout/retry. |
| [veterinariansApi.ts](E:/Furever/frontend/src/lib/veterinariansApi.ts) | Legacy normalized profile list/match/get/create/update, reviews CRUD, treatment-outcome list/create/update. Used only through unmounted VetLinkSection; no live rating/outcome directory exists. |

The generated [evidence.ts](E:/Furever/frontend/src/types/evidence.ts) describes image quality, detection/boxes, segmentation, appearance/color/coat/ears/tail, pose/keypoints/posture, morphometrics/confidences, gated depth, breed top candidate/alternatives/decision/calibration/OOD/mix, feature agreement, schema/time/stages/warnings. It is a compile-time interface, not runtime validation or proof these outputs exist. Most fields are not surfaced by the current photo UI. It contains no image-byte field by design; this alone does not prove every request/prompt boundary server-side.

## 6. Visual design and CSS cascade

### 6.1 Actual active design

Source order is authoritative: `theme.css` → `app.css` → `redesign.css` → `clay.css` → `motion.css`. Source: [main.tsx:5](E:/Furever/frontend/src/main.tsx:5).

The effective application is pastel clay-style, not the older gold/ivory glass/sidebar design described in comments. Clay tokens set lavender-grey ground `#f1f2fa`, dark plum ink `#383139`, secondary `#48404b`, pink accent `#f6a3ca`, mint `#c0efdc`, lavender `#ded0f9`, yellow `#f9e7a8`, cool blue `#c5e5fb`, and cream surface `#fffdf7`. Deep plum `#553c58` is used for some hero actions. Cream rounded trays, inset highlights, soft outer shadows, pill controls, sunken text inputs, and very large tight-letter-spaced headings dominate. Sources: [clay.css:8](E:/Furever/frontend/src/styles/clay.css:8), [clay.css:170](E:/Furever/frontend/src/styles/clay.css:170).

An external Google Fonts CSS import requests Instrument Sans weights 400/500/600/700. A locally named face first tries locally installed Instrument Sans, then the imported family, then generic sans-serif. There are no bundled font files in the inventoried frontend. Font availability/offline network behavior can change typography; source does not guarantee exact rendering. Body is 16px with line-height 1.55; small metadata ranges around 12–15px. Display headings reach roughly 5.5rem in Registry heroes and 6rem in pet heroes. Sources: [clay.css:1](E:/Furever/frontend/src/styles/clay.css:1), [clay.css:77](E:/Furever/frontend/src/styles/clay.css:77), [clay.css:263](E:/Furever/frontend/src/styles/clay.css:263).

Main registry/tool containers have width cap 80rem and responsive outer padding. Hero trays use up to 70px radius, shared surfaces 38px, small cards 25px, controls pill radius; phone overrides reduce some trays to 30/42px. Cards originally alternate mint/lavender/yellow/blue, but later `nth-child(n)` rules reset result/history/timeline/health/match cards to a quieter `#f4f0f4`. The colorful sequence is therefore not the final result-card appearance. Timeline cards lose shadows and retain a lavender left rule. Sources: [clay.css:93](E:/Furever/frontend/src/styles/clay.css:93), [clay.css:185](E:/Furever/frontend/src/styles/clay.css:185).

Primary buttons generally become pink with dark ink. Primary links inside Registry/passport heroes remain dark plum with cream text. Secondary buttons are cream; links use underlining in later Registry back/inline rules. Text fields use near-white backgrounds, a strong translucent border, 20px radius, and inset shadow. Registry input is wide; phone search stacks its button. Reference and preview images are square cropped; private gallery is 4:3; hero uses cover. Cropping is visual, not evidence selection.

### 6.2 Themes and obsolete layout

`theme.css` defines a complete gold/ivory palette and true-black dark palette; `index.html` sets remembered dark/light before paint, light by default. However clay CSS overrides key dark-root background/text/surface/primary variables back to the light pastel system. Some dark urgency/other inherited tokens survive, so selecting a remembered dark attribute does not yield the claimed complete black theme. There is no mounted theme-toggle control. Sources: [theme.css:114](E:/Furever/frontend/src/styles/theme.css:114), [clay.css:366](E:/Furever/frontend/src/styles/clay.css:366), [index.html](E:/Furever/frontend/index.html).

`redesign.css` retains full-height `.app-shell`, glass `.sidebar`, account avatar/footer controls, responsive sidebar, and `.app-main` rules. Current `App` renders none of those shell classes. Likewise dropzone, overlay picking, scan sweep/corners, pose skeleton, detailed breed alternatives, document scanner/extraction, medication cards, review ratings, ambient waves, and legacy profile-grid styling remain in `app.css` without corresponding current routed pages. They must not be presented as visible functionality. Source: [redesign.css:4](E:/Furever/frontend/src/styles/redesign.css:4), [app.css:83](E:/Furever/frontend/src/styles/app.css:83), [App.tsx:35](E:/Furever/frontend/src/App.tsx:35).

### 6.3 Responsive rules and concrete limitations

| Breakpoint / rule | Source-derived effect |
| --- | --- |
| 1100px | Registry sculpture narrows; hero gaps tighten |
| 760px | Main nav popover; Registry hero one column; sculpture smaller; sighting/found forms stack; identification grid one column; auth choice stacks; follow controls full width |
| 38rem (about 608px) | Registry profile/escalation actions stack; match cards stack; timeline heading stacks; preview max width 16rem; Registry padding 1rem |
| 600px | Intended private mood form/history stacking; history part is later overridden |
| 520px | Pet hero stacks with image first; add/details/reminder grids one column; gallery one column; assistant card stacks; reminder status wraps below copy |
| 460px | Registry hero padding and sculpture reduce; common trays use smaller padding/radius; facts become one column |
| Intrinsic sizing | Many min-width:0/max-width:100%/overflow-wrap:anywhere guards and safe auto-fit tracks prevent long IDs forcing width |

Sources: [clay.css:342](E:/Furever/frontend/src/styles/clay.css:342), [clay.css:370](E:/Furever/frontend/src/styles/clay.css:370), [app.css:1604](E:/Furever/frontend/src/styles/app.css:1604), [redesign.css:424](E:/Furever/frontend/src/styles/redesign.css:424).

Specific limitations:

- **Mood history mobile override:** the new grid row and 600px one-column rule appear before an older `.mood-history-row { display:flex }` block. The later equally specific declaration wins; there is no flex wrap or mobile flex-direction override. Grid-column rules on children do not fix flex layout. Long date/category/note/provenance rows can stay horizontal and cramped. Source: [redesign.css:433](E:/Furever/frontend/src/styles/redesign.css:433), [redesign.css:488](E:/Furever/frontend/src/styles/redesign.css:488).
- **Pet hero intermediate widths:** its right column has minimum 18rem and remains two-column until 520px, reducing copy space on small tablets/large phones. Add-pet/reminder forms likewise keep multiple columns until 520px. These are source risks, not measured overflow findings.
- **Chart scrolling:** `.mood-history-chart` has min-width 30rem and its wrapper scrolls horizontally. Any blanket “no horizontal scrolling anywhere” claim is inaccurate even if page-level overflow is controlled. Source: [redesign.css:436](E:/Furever/frontend/src/styles/redesign.css:436).
- **Action rows:** `.flow-actions` becomes a horizontal nonwrapping flex row at 480px. Pet cards can contain three substantial actions within narrower auto-fit card tracks. Intrinsic min-width guards do not establish that every such action row fits. Source: [app.css:241](E:/Furever/frontend/src/styles/app.css:241).
- **Unused tokens/classes:** `--dp-shadow-soft` is referenced but undefined; `.eyebrow`, `.registry-list-item`, and `.registry-error` occur in JSX without corresponding dedicated class rules in the five stylesheets. They inherit/base-render but do not have the bespoke styling their names might imply.
- **Urgency emphasis reduced:** clay’s grouped card rule sets border zero, overriding intended emergency finder/callout border treatments and priority panel borders. Textual urgency/badges remain, but older comments about strong bordered emergency cards do not describe the final cascade. High-priority summary has an alert role regardless of visual border.

## 7. Animation and interaction audit

Active animation is mostly CSS and a small observer hook, with no animation library. Sources: [motion.css](E:/Furever/frontend/src/styles/motion.css), [useSectionReveals.ts](E:/Furever/frontend/src/hooks/useSectionReveals.ts).

- Fine-pointer hover lifts result cards 3px and many links/buttons/nav actions 2px; press moves 1px and scales selected controls to .985. Standard feedback is 180ms; press 120ms. Hoverless devices cancel most lifts. Some older clay `button:hover` rules remain broader than the later fine-pointer group; the explicit hover-none override removes common button transforms.
- Mobile nav transitions visibility/opacity and a small vertical offset over 220ms. No spring physics, drawer overlay, or route transition is present.
- Selected registry/capture/auth sections settle from 6px below with opacity .94 to 1 over 400ms when first intersecting. Observer threshold is .05, handles dynamically inserted sections via MutationObserver, disconnects on cleanup, and skips animation if focused. Content is always visible without JavaScript observer enhancement.
- Match results, capture messages, alerts, review previews, photo previews, and auth errors use a 260ms 4px feedback entrance. Not every record-success message receives this selector.
- Registry sculpture objects float only for no-preference users: 9/7/8-second independent cycles with small 5–6px offsets and preserved rotations.
- Loading dots breathe for 1.5 seconds with stagger; indeterminate 38%-wide track travels back and forth over 1.8 seconds; skeleton bars breathe over 1.8 seconds. These convey waiting, not measured progress.
- `theme.css` globally shortens animation/transitions under reduced motion; motion and clay rules additionally remove transforms/transitions or animation, and loading uses static visible indicators. Observers skip setup for reduced motion. The observer hook does not subscribe to preference changes after mount.
- Paw cursor CSS is active on body and many interactive elements, using data-URL SVG with normal cursor fallbacks; text inputs with explicit text/search/email/number types and textarea retain I-beam. Not every text-like field has explicit type, and browser cursor support varies. It is separate from click-paw prints.
- `ClickPaw` print animation, canvas `Strands`, star-ring orbit, scan sweep, and ambient waves are not active routed visuals. StarBorder is mounted but its ring is explicitly hidden. The mere existence of keyframes/styles does not mean those effects are visible.

Sources for nonactive effects: [ClickPaw.tsx:26](E:/Furever/frontend/src/components/ClickPaw.tsx:26), [Strands.tsx:32](E:/Furever/frontend/src/components/Strands.tsx:32), [clay.css:166](E:/Furever/frontend/src/styles/clay.css:166), [app.css:492](E:/Furever/frontend/src/styles/app.css:492).

## 8. Accessibility audit

### Implemented strengths

- English document language and responsive viewport metadata; native links/buttons/forms/inputs; many semantic headings, sections, legends, labels, and datetime elements.
- Global Skip to main content, focusable main, pathname navigation focus/scroll reset. Main focus outline intentionally removed while individual controls retain focus indicators. Sources: [App.tsx:30](E:/Furever/frontend/src/App.tsx:30), [app.css:15](E:/Furever/frontend/src/styles/app.css:15).
- Final general focus ring is 3px plum with 4px offset; file picker has focus-within outline; match result has focused-result styling. Sources: [clay.css:58](E:/Furever/frontend/src/styles/clay.css:58), [clay.css:225](E:/Furever/frontend/src/styles/clay.css:225).
- Loading/empty-result/status updates often use polite live regions; errors commonly use alerts; urgent care summary has alert role; identity confirmation is assertive.
- Timeline filters use `aria-pressed` and labelled groups; navigation has a labelled landmark and expanded-state control. They are not falsely implemented as incomplete ARIA tabs.
- Urgency includes icon plus explicit text, not color alone. Reminder completion includes checked native state, text, and strike-through. Provenance labels make AI/community/owner/vet distinctions visible.
- Photo alternatives identify context; decorative sculpture and loading dots are hidden from assistive technology. Chart has SVG role/name/title/description and textual counts plus separate records.
- Many buttons are at least 44–48px tall, with full-row reminder and symptom labels and mobile stacking. Reduced-motion handling is substantial.

### Source-visible gaps and unverified areas

1. Private reminder title/due and lost-case markings/area/expiry lack explicit accessible labels; placeholders are incomplete substitutes, especially datetime. The assistant description textarea and manual vet address input also lack adequate names. Sources: [PrivateDogPage.tsx:304](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:304), [PrivateDogPage.tsx:306](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:306), [TriagePage.tsx:332](E:/Furever/frontend/src/pages/TriagePage.tsx:332), [TriagePage.tsx:605](E:/Furever/frontend/src/pages/TriagePage.tsx:605).
2. Edit-details visibility and lost disclosure do not move focus to the newly opened region or expose disclosure state/target. Hiding the details section after clicking Edit can remove the focused control without a deliberate new focus destination.
3. Pathname focus reset does not handle query-only context changes or assistant step transitions. The describe textarea autofocuses, but other question/result stages do not explicitly receive focus or announce their new heading.
4. Some operations use button text only or ordinary paragraphs: veterinarian authentication/report save, follow preference save, clinic lookup, full-timeline pagination. Long-wait/status behavior is inconsistent rather than universal.
5. `registry-profile` action success can replace the whole page with an alert because it shares fatal message state. This is both a workflow and announcement-semantics problem.
6. Sighting New/Existing radios lack shared `name`. The controlled UI enforces visual exclusivity but standard grouped keyboard behavior is not provided by that alone.
7. Mood chart dots have nested titles but are not keyboard-focusable; detailed accessible exploration relies on textual history. Loaded-only chart scope should be made explicit before calling it full history.
8. Some compact controls are below the broad 44px target: timeline filter minimum is 2.3rem and clinic actions set 36px. Actual layout/zoom/touch results were not measured. Source: [app.css:1086](E:/Furever/frontend/src/styles/app.css:1086), [app.css:1512](E:/Furever/frontend/src/styles/app.css:1512).
9. No per-route document title update exists. Browser title remains “Dog Health & Vet Support,” inconsistent with the Furever community/owner/vet route identities. Source: [index.html](E:/Furever/frontend/index.html).
10. No automated accessibility scanner, contrast computation, keyboard walkthrough, screen reader, 200% zoom, orientation, or physical-phone test was performed. Palette tokens, focus rules, and responsive CSS are evidence of implementation effort, not accessibility certification.

## 9. Claims, missing workflows, and prioritized findings

### 9.1 Claims that must remain qualified

| Wording / implied capability | What current frontend actually establishes |
| --- | --- |
| Existing passports remain available offline | Banner text; no service worker or persistent passport read cache in source. In-memory already-loaded content may remain, but cold offline navigation is not established. |
| Photos queue and retry when connected | Only already-reviewed sightings can queue, and only the mounted report page flushes. Found/private/match submissions do not queue. |
| Original metadata is not retained | Some files are reencoded client-side; many originals pass through and may enter local queue. Saved-file cleaning needs backend proof. |
| Dog-only/background-independent identity | API request/response and advisory copy; no frontend model evidence or accuracy validation. |
| Contact a rescue team | Navigation to Add sighting, without external contact or messaging operation. |
| Get help finding a vet | Starts guided assistant; locator appears only in final result. |
| Care-update notifications enabled | Preference PATCH; no visible inbox, push subscription, delivery channel, or delivery evidence. |
| Vet identity / verified records | UI preserves returned verification labels and registration data; no professional verification workflow is implemented. |
| Every photo shows all available AI evidence | Saves packet/status but displays a small subset; creation has no AI review/confirmation screen. |
| Full lost/found reunion workflow | Limited publication and found-report advisory result exist; candidate review, human confirmation, safe relay conversation, notification inbox are absent from routed source. |
| Private owner/caregiver isolation | Explicit scoped bearer requests and selected IDs; server authorization and data isolation need backend tests. Same-component stale state remains a frontend concern. |
| Dark mode / animated sidebar or scanner | Legacy components/styles; active clay overrides and current routes do not deliver those complete experiences. |
| Production completeness / safe health predictor | Cannot be established by source UI, static checks, plan checkboxes, or advisory copy. Dataset approval/abstention, safety, deployment, and device gates remain separate. |

### 9.2 Prioritized source findings

Priority here is practical audit triage, not a measured security severity or executed reproduction.

| Priority | Finding | Source anchor / consequence |
| --- | --- | --- |
| High | Registry follow success hides its own new management link | `RegistryProfilePage.tsx:41,82`; shared message forces early return |
| High | Vet report drafts are shared across all pet cards | `PrivateVeterinarianPage.tsx:22,56`; wrong-pet Save can submit another card's draft |
| High | Paused lost alert has no further action and blocks new alert | `PrivateDogPage.tsx:306`; no resume/recovery controls for paused status |
| High | Pet creation is partially committed before photo pipeline ends | `MyDogsPage.tsx:44`; failure hides already-created pet until reload and retry can duplicate |
| Medium | Same-route suggested sighting code is not adopted | `SightingCapturePage.tsx:14,177`; query changes do not update initialized state |
| Medium | Follow token not reconstructed, marker not cleared on revoke | `RegistryProfilePage.tsx:26,89`; return/reload can strand management access |
| Medium | Profile optional fields omit blank values | `PrivateDogPage.tsx:150`; explicit clearing is not sent |
| Medium | Owner/vet/contributor auth/navigation are separate and inconsistently reactive | `MainNav.tsx:12`, `AuthProvider.tsx:33`; token existence/stale header/logout ambiguity |
| Medium | Photo/reminder/breed refresh leaves split local state stale | `PrivateDogPage.tsx:185,210,271`; timeline/hero/detail discrepancies |
| Medium | Pet-ID changes retain old local state until new load | `PrivateDogPage.tsx:93`; no full reset/generation boundary for mutations/SSE |
| Medium | SSE operations lack overall deadline/unmount cleanup at page level | `api.ts:405`, `PrivateDogPage.tsx:182`, `MyDogsPage.tsx:49` |
| Medium | Private image errors remain loading; raw fetch lacks shared safeguards | `PrivateDogPage.tsx:117`; no visible error/retry for broken image fetch |
| Medium | Mobile mood stacking is overridden by later flex CSS | `redesign.css:433,488`; intended narrow-row grid does not win |
| Medium | Private/anonymous assistant lacks intended outer shell padding | `TriagePage.tsx:115`, `redesign.css:27`; `.app-main` is not rendered |
| Medium | Offline banner overstates cold-read and automatic retry capability | `OfflineBanner.tsx:21`, `SightingCapturePage.tsx:78` |
| Medium | Found result remains stale when inputs change/new request fails | `FoundReportPage.tsx:17`; success is not tied to visible current draft |
| Medium | Timeline pagination error discards visible history screen | `PrivateDogTimelinePage.tsx:56,67`; error branch hides load-more recovery |
| Medium | Veterinary data loader ends before histories and batches failures | `PrivateVeterinarianPage.tsx:37`; temporary false empty states/all-or-nothing data |
| Medium | Explicit labels/disclosure focus are missing in several active forms | private reminders/lost fields, assistant description, manual address |
| Medium | Error fallback is photo-specific for unrelated validation failures | `api.ts:264`; account/record errors can be misleading |
| Low | No routed 404 or per-page titles | `App.tsx:65`, `index.html`; unknown routes silently become Registry |
| Low | Dormant features/styles suggest more scope than current UI | ThemeToggle, scanner, reviews, medications, VisitForm, Strands, ClickPaw |
| Low | Undefined hero shadow and unstyled semantic classes | `clay.css:261`; incomplete visual details, not a build failure |

### 9.3 Missing current frontend capabilities worth explicitly recording

There are no current routed workflows for contributor registration, street-dog naming lock/alias submission/correction/moderation, caregiver invitation/member administration, owner notification inbox, safe relay conversation, found-report management, public lost-alert detail, lost-match human review/confirmation, medical document scan/OCR/extraction review, medication CRUD, normalized veterinarian directory/rating/outcome submission, profile export/account deletion, password recovery, or restored archived pets. Some have legacy APIs/types/styles, and some may exist server-side. Their existence elsewhere must not be converted into a claim that a current frontend user can complete them.

## 10. Verification and audit boundary

Executed against the current frontend:

- `npm run typecheck` — passed, exit code 0; `tsc --noEmit -p tsconfig.app.json`.
- `npm run lint` — passed, exit code 0; Oxlint produced no reported finding.
- `git diff --check` — passed, exit code 0. Git emitted existing LF-to-CRLF normalization warnings for clay/motion CSS; no whitespace error was reported.
- Initial `git status --short` established preexisting modified frontend/backend/documentation files, untracked source/migration/test/private-media files, and `SUBMISSIONS`. Those existing changes were not edited for this audit. No commit/push was made.

No production build was run during this audit, to avoid generating output for a documentation-only request. No backend/full test suite, live service startup, model request, browser screenshot, real data mutation, security penetration test, or accessibility certification is claimed. Passing static checks does not invalidate the workflow defects documented above.

### Complete source-reading ledger

All modules below were read in full, including unmounted modules. Physical source line counts total 8,742 across 55 files at inspection time.

| Area | Files |
| --- | --- |
| Entry (2) | `frontend/src/App.tsx`; `frontend/src/main.tsx` |
| Pages (14) | `FoundReportPage.tsx`; `LoginPage.tsx`; `MyDogsPage.tsx`; `OwnerLoginPage.tsx`; `PrivateDogPage.tsx`; `PrivateDogTimelinePage.tsx`; `PrivateVeterinarianPage.tsx`; `RegistryFollowPage.tsx`; `RegistryMatchPage.tsx`; `RegistryPage.tsx`; `RegistryProfilePage.tsx`; `SightingCapturePage.tsx`; `SignInPage.tsx`; `TriagePage.tsx` — all under `E:/Furever/frontend/src/pages/` |
| Components (15) | `AuthProvider.tsx`; `CareEscalationPanel.tsx`; `ClickPaw.tsx`; `ClinicList.tsx`; `LoadingStatus.tsx`; `MainNav.tsx`; `OfflineBanner.tsx`; `PhotoCapture.tsx`; `RegistryJourney.tsx`; `StarBorder.tsx`; `Strands.tsx`; `ThemeToggle.tsx`; `UrgencyBadge.tsx`; `VetLinkSection.tsx`; `VisitForm.tsx` — all under `E:/Furever/frontend/src/components/` |
| Hooks (5) | `useAuth.ts`; `useSectionReveals.ts`; `useTheme.ts`; `useTriage.ts`; `useVetLocator.ts` — all under `E:/Furever/frontend/src/hooks/` |
| Libraries (13) | `api.ts`; `assessmentsApi.ts`; `dogsApi.ts`; `downscale.ts`; `extractionsApi.ts`; `moodsApi.ts`; `offlineQueue.ts`; `ownersApi.ts`; `privateVeterinariansApi.ts`; `triageApi.ts`; `vetApi.ts`; `veterinariansApi.ts`; `visitsApi.ts` — all under `E:/Furever/frontend/src/lib/` |
| Styles (5) | `app.css` (1,613 lines); `clay.css` (414); `motion.css` (91); `redesign.css` (664); `theme.css` (292) — all under `E:/Furever/frontend/src/styles/` |
| Types (1) | `E:/Furever/frontend/src/types/evidence.ts` (356 lines) |

The local manual loading-test server (`E:/Furever/frontend/scripts/loading-test-server.mjs`) supplies artificial delayed/failing registry/triage responses and starts a separate Vite instance. It is a controlled fixture, not production request behavior or an automated end-to-end test. The frontend README is still generic Vite-template guidance, not a comprehensive user/deployment manual. Neither changes the route and behavior conclusions above.
