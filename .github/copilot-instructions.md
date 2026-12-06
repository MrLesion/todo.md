# Copilot Instructions – Markdown Task Workspace

## Project Overview

Build a lightweight, local-first desktop application for managing tasks, ideas and developer notes using Markdown files.

The application must be portable, easy to maintain, and independent of databases, remote services or external infrastructure.

## Technology Stack

- **Language:** Python
- **Desktop UI:** PySide6 / Qt
- **HTML previews:** Qt WebEngine (optional component)
- **Content format:** Markdown with YAML front matter
- **Persistence:** Local filesystem
- **Testing:** pytest
- **Packaging:** PyInstaller

Do not introduce:
- SQLite or other databases.
- Local web servers or backend APIs.
- Cloud services or synchronization.
- DevOps API integrations.
- Unnecessary frameworks or dependencies.

## Architecture

Keep the application separated into distinct layers:

1. **UI:** Qt windows, widgets, navigation, dialogs and interactions.
2. **Domain:** Categories, workflow items, ideas, priorities and statuses.
3. **Workspace:** Filesystem repository, Markdown parsing, validation and file operations.
4. **Preview:** Isolated HTML and asset rendering.
5. **Preferences:** Application-level settings only.

UI components must not directly manipulate workspace files. All workspace operations must go through the repository/service layer.

Keep business logic independent of PySide6 wherever practical so it can be tested without launching the desktop application.

## Workspace Structure

The selected workspace folder is the single source of truth.

```text
workspace/
├── categories/
│   ├── todo/
│   │   ├── category.md
│   │   ├── <item-id>.md
│   │   └── assets/
│   │       └── <item-id>/
│   └── ideas/
│       ├── category.md
│       ├── <item-id>.md
│       └── assets/
└── .trash/
    └── <deletion-id>/
```

Create the default Todo and Ideas categories when initializing an empty workspace.

### Categories

Support user-created categories with two built-in types:

- `workflow`
- `ideas`

Each category has a stable ID, title, type and Markdown description.

Category types cannot be arbitrarily extended.

### Workflow Items

Workflow items share the following fields:

- Stable ID
- Title
- Status
- Priority
- Description
- Links
- People
- Notes
- DevOps task ID references
- Created and modified timestamps

Use shared, configurable application-level workflow statuses.

Priority is a fixed ordered scale:

- Low
- Medium
- High

DevOps IDs are references only. Never implement authentication, lookup or synchronization.

### Ideas

Ideas are content-focused Markdown documents.

Support:
- Markdown content.
- Referenced local images.
- HTML previews.
- Relative asset paths.

Ideas do not use workflow statuses or priorities.

## UI and Interaction

Provide a clean, modern desktop interface.

### Navigation

- Workspace selection.
- Category navigation.
- Todo and Ideas defaults.
- Category management.
- Trash access.

### Workflow Views

Support both:

**List View**
- Sortable and filterable.
- Clear status and priority indicators.
- Easy access to item details.

**Kanban View**
- Group by status or priority.
- Drag and drop between groups.
- Update the underlying Markdown when an item is moved.
- Provide clear visual drop targets.

List and Kanban must use the same underlying item model and repository.

### Ideas View

Provide a content-focused list and detail view with Markdown editing and HTML preview.

### General UX

- Prefer native desktop interactions.
- Keep navigation and common actions accessible.
- Use dialogs for destructive or potentially conflicting operations.
- Provide clear error messages.
- Never silently discard user data.

## Filesystem and Data Integrity

The filesystem is the only content persistence layer.

All file operations must follow these rules:

1. Validate paths and metadata before modifying files.
2. Use stable IDs rather than titles for filenames.
3. Use workspace-relative paths for assets.
4. Write changes to temporary files in the same directory.
5. Replace files atomically.
6. Detect external modifications before overwriting existing files.
7. Report conflicts and offer reload instead of silently overwriting.
8. Preserve malformed or invalid source files.
9. Allow individual categories and items to fail parsing without preventing the rest of the workspace from loading.

Never replace invalid content with default values.

### Trash and Recovery

Deleting an item must move its Markdown file and associated assets into a uniquely identified Trash entry.

Deleting a category must move its entire folder into Trash.

Trash must:
- Preserve original relative paths.
- Support restoration.
- Detect restoration conflicts.
- Support explicit permanent deletion.

Permanent deletion must always require an explicit user action.

## HTML Preview Security

HTML previews may contain interactive JavaScript prototypes.

Use Qt WebEngine with:

- JavaScript enabled.
- No application bridge or exposed privileged objects.
- No direct filesystem URL access.
- Restricted access to explicitly associated local assets.
- Isolated preview origin.
- Navigation restricted to the preview origin.
- External links opened explicitly through the system browser.

Never allow preview content to access unrelated workspace files or application functionality.

The preview component must be optional at runtime.

## Application Preferences

Application preferences may store:
- Last-opened workspace.
- Window geometry.
- UI preferences.

Preferences must never become a secondary content store.

All categories, items and attachments belong in the selected workspace.

## Development Standards

- Keep modules focused and responsibilities clearly separated.
- Prefer small, reusable components.
- Avoid unnecessary abstractions and dependencies.
- Handle filesystem and parsing errors explicitly.
- Use type hints where useful.
- Add tests for domain logic and filesystem operations.
- Test file conflicts, malformed Markdown, Trash restoration and path validation.
- Keep UI logic out of repository classes.
- Do not silently change the workspace format.

## Implementation Priorities

Implement in logical, independently testable stages:

1. Workspace initialization and Markdown repository.
2. Category and item models.
3. CRUD operations and Trash.
4. Workflow list view.
5. Workflow Kanban view and drag-and-drop.
6. Ideas management and Markdown editor.
7. Secure HTML preview.
8. Application preferences.
9. Packaging and distribution.

Always preserve the file-backed architecture and existing workspace compatibility when adding functionality.

Before implementing a feature, inspect the existing architecture and reuse existing services and models rather than introducing parallel implementations.