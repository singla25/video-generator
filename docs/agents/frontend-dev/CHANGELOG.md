# Frontend developer — Changelog

Newest first. One entry per task.

## 2026-12-24 - BATCH-PAGE-STATUS (found while recording the demo)
- A batch that finished or paused by itself kept saying "Running" on its page, with Pause and Cancel buttons, until the page was reloaded. The page now asks for the batch again while it runs.
- The picture on a template card is cropped near the top, so an upright video shows the face and not only the body.
- Files: `frontend/src/api/queries.ts`, `TemplateCard.tsx`. Tests: two cases in `batch-detail.test.tsx`; the crop was checked by eye. No open issues.

## 2026-12-23 - LISTEN-FIRST
- Last wizard step: "Check spoken spellings" is now "Check and listen to the names". "Listen to these names" has the page spoken, with progress; each name then has Play and Say it again. A corrected spelling must be spoken again. Waiting stops with a message after 3 minutes without a new name.
- Files: `pages/wizard/useNameVoices.ts`, `pages/wizard/NameVoice.tsx`, `pages/wizard/SpellingReview.tsx`. Tests: `name-voices.test.tsx`, e2e full flow.

## 2026-12-23 - V1-POLISH (problems found by the Mac test)
- Settings (read only: what is set, limits, health, how to change it) and Help pages replace "coming soon".
- History has a Status column and no success rate while a batch runs. A batch without a name shows its day and time.
- The wizard warns when the first row looks like a person instead of column titles.
- Phones: the menu is behind a button and no page is wider than the screen. Template cards show the first frame. "Retry failed" only shows when something failed. Contrast fixed on Templates and the batch page.
- The upload box offers only MP4 and MOV and refuses WebM and MKV before the upload. The note about the spoken suffix points to Settings.
- `pages/PlaceholderPage.tsx` is no longer used; deleting it needs the Admin's OK.
- Tests: `v1-polish.test.tsx`; three older tests changed for the new wording and formats.

## 2026-12-22 - EDIT-NAMES
- New template form has "Name in the dropdown" with suggestions when taken; rename on the template card; "Edit row" on batch rows; "Rename batch" on the batch page.
- Tests: `edit-names-rows.test.tsx`; four template-form test files and the e2e flow fill the new required field.

## 2026-11-17 - RP-FE-GREEN (render providers, phase a)
- Step 1: radiogroup "Data class" (Real data default, Demo or learning data); demo needs the confirm checkbox, else Next is disabled with a hint. The batch create call sends data_class and, for demo only, confirm_demo=true. Changing the class forgets the draft batch.
- "Approve preview" opens the dialog "Choose where to render" (radiogroup "Render provider"): kind, estimated time and cost or "not measured yet", remaining credit or "No cap". Not-ready and refused providers are disabled with their reason (aria-describedby); data-class-refused ones are hidden; nothing preselected. "Approve with this provider" posts {provider_id}; API refusals show in role=alert, the dialog stays open and reloads the list.
- Batch page: PauseNotice shows pause-reason (role=status) and spend-summary ("$4.95 of $5.00") for a PAUSED batch with a reason.
- Files: api/types.ts, api/queries.ts (useProviders), format.ts, pages/WizardPage.tsx, pages/BatchDetailPage.tsx, pages/wizard/{DataClassChoice,ProviderChooser,ProviderOption,PreviewPanel,StepUpload,StepMap}.tsx, pages/batch/PauseNotice.tsx.
- Tests: Vitest 626/626; typecheck, lint, format:check, build green. No test edited, no dependency added.

## 2026-10-31 - DD-37 extension fallback
- `templates/videoRules.ts`: `isVideoFile` accepts video/* or an empty type with .mp4/.mov/.m4v/.mkv/.webm (case-insensitive); other non-empty types refused. `accept` left as `video/*` because TT-DD37-D-P1 asserts it exactly; adding the extensions needs that test changed (Admin/CEO decision). Tests: 488/488.

## 2026-10-31 - FE-GREEN (DD-37: batch lists, start limit, delete template, new template form)
- Batch lists: `pages/BatchListPage.tsx` and `components/BatchListTable.tsx` on /batches/running|completed|failed (replaces the "coming soon" placeholders); `useBatchView` in `api/queries.ts` polls every 5 s for running only; `BATCH_LIST_POLL_INTERVAL_MS` in `config.ts`.
- Shared: `components/Pager.tsx` (History uses it too); `formatDate`, `formatMegabytes`, `formatProgress` in `format.ts`; `useTemplateNames` hook.
- Wizard step 4 "Videos to generate": `pages/wizard/VideoCountChoice.tsx` (radio group, Custom number field, summary) and `pages/wizard/videoCount.ts` (pure rules). `StepOutput` posts `limit` only when fewer videos than rows are wanted (`startBody`); `startBatch` and `StartBody` added. The start dialog shows the planned count.
- Delete template: `pages/templates/DeleteTemplateDialog.tsx` on `ConfirmDialog` (new optional `pending` and `error` props); `useDeleteTemplate` in `api/queries.ts`; Delete button on `TemplateCard`.
- New template form: `pages/templates/VideoDropZone.tsx` (label named "Template video", click or drop, dashed box with inline SVG icon, highlight while dragging, file name and MB, Remove file), `pages/templates/videoRules.ts`. `NewTemplateForm` keeps the upload flow; helper text under "Word to replace".
- Decisions (defaults, undo by reverting this commit): size shown in decimal MB (1,000,000 bytes). A file must have a video/* MIME type and a supported extension (the old extension check is kept).
- Test defect to note for the CEO: `tests/frontend/unit/start-limit.test.tsx` header says Custom accepts 1 to N-1, but TT-DD37-B-E2 and the message "Enter a number from 1 to N" require N to be accepted. Implemented 1..N (N sends no limit); test bodies were followed, nothing edited.
- Open: some systems report an empty MIME type for .mkv, so such files are refused with "Choose a video file." (N3 requires the MIME type to decide). Not changed; Admin to decide.
- Tests: full Vitest 479/479 (was 406/479); typecheck, lint, format:check and build exit 0. Not run: `scripts/build_docs.py` (CEO).

## 2026-10-28 - FIX-WORKER-3
- `useSystemStatus` (2 s polling of GET /system/status) and `useBatchList({poll})` in `api/queries.ts`; `SystemStatus` type; `SLOW_PREVIEW_MS` in `config.ts`.
- `layout/WorkerBanner.tsx` in the app shell: role=alert, only when worker_alive is false and a batch has queued rows or a pending preview; silent while loading or failing.
- `PreviewPanel`: after 30 s pending shows "Preview is taking longer than expected" (names the worker only when the status read says it is down) plus Retry.
- Tests: worker-health.test.tsx 24/24; full suite 313/313. Open: none.

## 2026-10-28 - FIX-UPLOAD-3
- Uploads (wizard sheet, Validate sheet, new template, consent) go through one XHR helper `apiUpload` in `src/api/client.ts` (CSRF, 401, error envelope, plain-words messages for 413/500/503/network/timeout) and the `useUpload` hook (progress, error, Retry, cancel, abort on unmount, one request at a time).
- `UploadFeedback` shows role=progressbar or the error via `ErrorState` (new `retryLabel` prop). Consent refuses 0-byte files.
- `test-support/xhr-formdata.ts` (Vitest setup in `vite.config.ts`): jsdom XHR cannot send the Node FormData that tests/setup installs, so it is encoded as multipart. Test-only.
- Tests: upload-feedback.test.tsx green, Vitest 277/277. Playwright not run (needs the backend).

## 2026-10-20 - W-4 fixes
- Batch detail header and ring use the counts of the rows page (same snapshot as the table); rows refetch after every status poll. Current-batch panel shows completed / renderable and skipped separately.
- Files: `BatchDetailPage.tsx`, `RowsTable.tsx`, `CurrentBatchPanel.tsx`, `api/types.ts`. Vitest 209 pass. Open: none.

## 2026-10-20 - DD-21/22/23 fixes
- `API_PREFIX = '/api'` (client `apiUrl`, all download/video hrefs, dev proxy forwards only `/api`).
- Slot editor with Confirm slot / "Slot confirmed" on the Templates card and wizard step 3 (explicit confirm; preview no longer auto-confirms).
- `chipColors.ts` AA colour pairs applied inline; chart uses a fixed-width BarChart (hatch fills now render in jsdom) and weekly buckets are calendar-based.

## 2026-10-19 - F6 prep (DD-18, DD-19)
- Removed `test-support/` and its setupFiles entry (glue now lives in tests/frontend/support).
- RowsTable row Retry posts `/batches/{id}/rows/{n}/retry`; wizard step 3 plays the template video and marks the slot on the timeline.

## 2026-10-19 - F5
- BatchDetail (stats, failure reasons, inline preview, exports, pause/resume/cancel/delete with dialogs), Templates (cards, consent upload, new template form), History, Security; ConfirmDialog; `useBatchAction` now guards double submits and supports cancel.
- Open: AC5-P10 (test defect) and the DD-18 per-row retry tests (AC4-P6/P11/N2) are not wired yet.

## 2026-10-19 - F4
- New batch wizard (4 steps, draft resume, preview gate, idempotent start) in `src/pages/WizardPage.tsx` and `src/pages/wizard/*`.
- `test-support/node-fetch-types.ts` (Vitest setup): lets multipart uploads built from jsdom files reach MSW handlers (jsdom vs Node File/FormData mismatch).
- Open: TT-UI-AC5-P10 cannot pass (toHaveValue does not accept asymmetric matchers; test should use toHaveDisplayValue).

## 2026-10-19 - F3
- OverviewPage (KPI cards, Videos generated chart with hatched bars, current batch panel, polling, error/empty/loading), RowsTable, api/queries, api/types, format helpers. Typecheck is green again.
- Open: AC9-N4 and AC12-P1 need BatchDetailPage (F4).

## 2026-10-19 - F2
- App routing, api/client (CSRF, ApiError, 401 handler), LoginPage with 429 countdown, AppShell (sidebar, header, skip link, security banner), StatusChip, CountUp, Skeleton/ErrorState/EmptyState, useReducedMotion; other pages are placeholders.
- `tsconfig.tests.json` type-checks `tests/frontend` (typecheck script runs both). Fails only until RowsTable exists (F4).
- Open: AC9-N3/N4 and AC12-P1/P3 need the F3/F4 pages.

## 2026-10-19 - F1a round 3 (DD-15)
- Migrated to Tailwind 4.3.3 with @tailwindcss/vite; removed tailwindcss 3, postcss, autoprefixer, postcss and tailwind configs. Tokens moved to `@theme` in `src/index.css`. npm audit: 0 findings.

## 2026-10-19 - F1a
- Tooling scaffold in `frontend/`: Vite 8, React 19, TS 6 strict, Tailwind 3.4 (design tokens), Vitest 5, Playwright, ESLint 10, Prettier. Exact pinned versions.
- Placeholder `src/main.tsx` (no screens), logo copied, `frontend/.gitignore`.
- Tests added: none (tester next). Open: `@types/react`, `@types/react-dom`, `@types/node` are NOT approved but will be needed for TSX components; asked CEO.

## 2026-10-18 — SETUP
- Agent created.

## 2026-10-28 - L5
- AI-mode badge in AppShell, Next hint, fake-mode template note, Spoken name + Confirm spelling gating Approve preview (local mode).
- Files: api/queries.ts, api/types.ts, layout/AiModeBadge.tsx, layout/AppShell.tsx, pages/wizard/{PreviewPanel,StepUpload}.tsx, pages/templates/TemplateCard.tsx.
- Tests: ai-mode.test.tsx 17 pass; full Vitest 330/330.
- 2026-10-30 F-UI-controls: Overview batch controls (Delete draft, Pause/Resume, Cancel batch with confirm), draft rows read "Not started". Files: CurrentBatchPanel, RowsTable, StatusChip, OverviewPage, api/queries (useDeleteDraft). Tests: overview-batch-controls 17/17.
- 2026-10-31 F-PROG: preview progress list (Preparing, Speaking the name, Matching the lips, Finishing), local first-run note, mode-aware slow warning (30 s fake, 180 s local), fake-AI note in Preview panel. Files: config.ts, api/types.ts, pages/wizard/{PreviewPanel,PreviewProgress,PreviewNotes}.tsx. Tests: preview-progress.test.tsx 55/55; full Vitest 402/402.

## 2026-10-31 - FE-GREEN2 (DD-38)
- Confirm spelling sends the confirm, then a new preview (only after the confirm succeeds); hint "Confirm to hear the preview with this spelling." under the field.
- Running page: "Not started" section (DRAFT batches from `view=drafts`, polled) with Continue setup and Delete draft; no request from the completed and failed views.
- Overview: a DRAFT shows "Continue setup" instead of "Start batch" and its Queued tile reads "Not started".
- Wizard resume (`?batch=`): DRAFT with sheet data opens step 3 (also when approved; Next goes to step 4, as before); 404 shows the API message as an alert with Back to Overview; a non-draft shows "This batch can't be continued."; no sheet data shows the message with Delete draft.
- Files: api/queries.ts (useDraftBatches, useDeleteDraft onDone), components/{DeleteDraftDialog,DraftsSection,KpiCards,CurrentBatchPanel}.tsx, pages/{BatchListPage,OverviewPage,WizardPage}.tsx, pages/wizard/{PreviewPanel,NoSheetDraft,resume}.ts(x).
- Tests: full Vitest 544/544; typecheck, lint, format:check, build green. No test edited.
- 2026-10-31 FE-GREEN2 follow-up: the real GET has no `report`, only `counts`. Resume now counts valid rows as report.valid_rows when a report exists, else counts.total - counts.skipped; no sheet data only below 1; otherwise step 3 with a report built from the counts. Files: pages/wizard/resume.ts. Tests: full Vitest 547/547; typecheck, lint, format:check, build green.
- Open: Overview rows table keeps its own draft labels (unchanged); docs/html not regenerated (outside this task's paths).

## 2026-10-31 - FE-GREEN (DD-40)
- Several name slots in the slot editor (wizard step 3 and the Templates card): "Add another name slot" adds a Slot N pair (up to 5 slots in all), each extra pair has "Remove slot N"; removing renumbers the rest. Extra pairs prefill from `extra_slots`.
- Client checks run while typing; Save slot is disabled and each message shows as a role=alert: "Slots must not overlap or touch." (gap under 0.2 s, checked after sorting), "Fill in every slot or remove it.", "Each slot must end after it starts.", "Slot N ends after the video." (extra slots only). The primary slot keeps its existing messages.
- PUT body is `{start_s, end_s, extra_slots}` with numbers, extra slots sorted by start, `[]` when none. Confirm stays off while the typed extra slots differ from the saved ones.
- Template card: "Slot 4.2 s - 5.1 s" for one slot, "Slots 2 s - 3 s, 10 s - 11 s" for several.
- Template type gains `extra_slots` and `slots`. Editor remounts when the saved slots change (`slotStateKey`).
- Files: api/types.ts, pages/wizard/{SlotEditor,SlotField,ExtraSlotRow,slotChecks,StepSlot}.tsx/ts, pages/templates/TemplateCard.tsx.
- Tests: full Vitest 600/600 (48 DD-40 tests now green); typecheck, lint, format:check, build green. No test edited.
- Open: negative extra start is not refused locally (the API validates it; no message was specified); docs/html not regenerated (outside this task's paths).

## 2026-11-13 T3-frontend (dashboard image)
- Dockerfile.frontend: node:22-alpine build (npm ci, npm run build); final stage nginx-unprivileged on 8080, USER 101.
- frontend/docker/nginx.conf: API prefix proxied to the api service on port 8000 (prefix kept); SPA fallback to index.html.
- Tests: frontend tests in tests/unit/meta/test_docker_stack.py green. No image built, no dependency added.

## 2026-11-18 - PR #24 CI fixes (scroll regions, chooser preselection)
- Added `ScrollRegion` (focusable, labelled, overflow-x-auto, focus ring); used in Drafts, Batches, Rows, History and Sheet preview tables (axe scrollable-region-focusable).
- `ProviderChooser`: the only selectable provider is preselected, derived as `chosen ?? onlySelectable` (a user choice always wins).
- Files: frontend/src/components/{ScrollRegion,BatchListTable,RowsTable,DraftsSection}.tsx, pages/HistoryPage.tsx, pages/wizard/{StepMap,ProviderChooser}.tsx.
- Tests: none added (red tests from tester); Vitest 646/646.
- 2026-11-22 C-F1: SchemaBanner (BL-8) shows the server's migration message when the database is behind or a call answers DB_NEEDS_MIGRATION; error states hidden meanwhile. Files: frontend/src/layout/SchemaBanner.tsx, api/migrationState.ts, api/client.ts, api/types.ts, components/states.tsx, layout/AppShell.tsx.
- 2026-11-22 A-F1 (BL-6): closest-match "Use this word" buttons in the slot editor (frontend/src/api/candidates.ts, pages/templates/CandidateButtons.tsx; edits to NewTemplateForm, SlotEditor, TemplatesPage, api/types.ts); Vitest 660/660.
- 2026-11-22 D-F1 (BL-5): ProviderChooser shows a role=note about the spend-cap overshoot when an offered provider has a cap (frontend/src/pages/wizard/ProviderChooser.tsx); Vitest 682/682.
- 2026-11-22 BL12-F1 (BL-12): SpokenSuffixNote shows the role=note spoken-suffix text in the Preview panel once status is loaded (frontend/src/pages/wizard/PreviewNotes.tsx, PreviewPanel.tsx; api/types.ts adds spoken_suffix). Vitest 702/702 across 35 files; the new spoken-suffix-note test file passes 20/20.
- 2026-12-23 LIP-3: 'Higher quality lip sync' checkbox on the upload step, shown where set up. Test: lipsync-choice.test.tsx.

## 2026-12-23 (PR 83 follow-up)
- Higher quality lip sync checkbox is disabled unless the batch is demo or learning data.

## 2026-12-23 LOGIN-EYE
- Eye button on the login page shows and hides the password; masked again on submit.
- Files: frontend/src/pages/LoginPage.tsx. Tests: TT-UI-AC9-P6, E9 in tests/frontend/unit/auth.test.tsx. Open issues: docs/html not regenerated (another open PR regenerates it).
