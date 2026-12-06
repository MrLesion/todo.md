# Tasks

## 1. Python desktop foundation

- [x] 1.1 Create the Python package, application entry point, and dependency configuration for PySide6, Qt WebEngine, Markdown/front-matter handling, and tests; verify dependencies install and the application launches to an empty desktop shell.

## 2. Workspace format and persistence

- [x] 2.1 Implement category and item Markdown parsing, validation, and serialization with stable IDs; verify round-trip tests preserve supported fields and malformed-file tests confirm source files remain unchanged.
- [x] 2.2 Implement workspace selection, scanning, refresh, and first-use Todo/Ideas creation; verify tests using temporary folders cover empty and existing workspaces.
- [x] 2.3 Document the category/item folder layout, front-matter fields, and asset references in a workspace-format guide; verify its examples parse using the application’s loader.

## 3. Category and item management

- [x] 3.1 Implement category creation and editing for the built-in workflow and ideas types; verify tests cover persisted metadata and duplicate or invalid category paths.
- [x] 3.2 Implement workflow and idea item editing, including links, people, notes, DevOps references, and image/HTML asset references; verify storage tests cover create, update, reload, and asset resolution.
- [x] 3.3 Build the category sidebar and item detail/edit views in Qt; verify UI tests cover category selection and editing both workflow and idea items.

## 4. Workflow list and kanban interactions

- [x] 4.1 Build the workflow list and kanban views with status/priority grouping and consistent item presentation; verify UI tests show the same persisted items and fields in both views.
- [x] 4.2 Implement drag-and-drop between status and priority groups in both views; verify UI tests confirm each drop persists the changed field and survives workspace reload.
- [x] 4.3 Add user guidance for list/kanban grouping and drag-and-drop; verify the documented steps match the implemented controls.

## 5. Safe file operations and previews

- [x] 5.1 Implement atomic file writes, external-edit conflict detection, and recoverable Trash for items, categories, and assets; verify tests cover restore, occupied restore destinations, and explicit permanent deletion.
- [x] 5.2 Implement interactive HTML previews in an isolated Qt WebEngine context with no application bridge or unrelated file access; verify preview tests cover working page interactions and blocked access beyond supplied assets.

## 6. Application integration

- [x] 6.1 Run end-to-end acceptance tests for creating a workspace, editing and reopening items, switching views, drag-and-drop, Trash recovery, and HTML previews; verify the complete test suite passes.
- [x] 6.2 Document installation, launch, workspace selection, and backup/recovery behavior; verify the documented setup and launch commands work in a clean Python environment.
