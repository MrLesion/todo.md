# Design

## Context

This is a greenfield Python desktop application; the repository currently contains no application code or existing workspace format. The user-selected folder is the durable source of truth, and a single developer uses the app at a time. See proposal.md for motivation and specs/markdown-task-workspace/spec.md for required behavior.

## Goals / Non-Goals

**Goals:**
- Keep workspace content portable, human-readable, and editable with ordinary Markdown tools.
- Keep filesystem operations and UI state consistent when items are edited, moved to Trash, or restored.
- Provide predictable drag-and-drop for both workflow status and priority.
- Allow interactive HTML prototypes without granting preview content access to the application or unrelated files.

**Non-Goals:**
- Multi-user collaboration, remote synchronization, or a server-backed workspace.
- DevOps authentication, task lookup, or synchronization.
- User-defined item schemas or category types.

## Decisions

### Python desktop UI

Use PySide6/Qt for the desktop shell, navigation, dialogs, list, and kanban views. Keep UI widgets separate from workspace operations through a small domain/service layer so the file format and behavior can be tested without launching the UI. A native toolkit is preferred over a local web server because this is a single-user desktop app and Qt provides native drag-and-drop and filesystem dialogs.

Represent workflow items through a shared view model. Both list and kanban views can group by status or priority; dragging an item between groups changes the selected field. The initial priority scale is a fixed ordered set of Low, Medium, and High, keeping drop targets consistent. Ideas use a content-focused list and detail/preview view rather than workflow status columns.

### Workspace layout and Markdown format

Use a dedicated `categories` directory under the selected workspace. Store each category in a folder with `category.md`; store item files and their assets alongside it:

```text
workspace/
  categories/
    <category-slug>/
      category.md
      <item-id>.md
      assets/
        <item-id>/
  .trash/
    <deletion-id>/
```

`category.md` uses YAML front matter for a stable category ID, title, and built-in type (`workflow` or `ideas`), with the description in its Markdown body. Each item file uses YAML front matter for its stable ID and structured fields; its Markdown body holds description, notes, or idea content. Keep item filenames based on stable IDs rather than titles so renaming an item does not move its file. Store asset references as workspace-relative paths.

On first use, create the Todo workflow category and Ideas category. New categories use one of the same built-in types. Store the last-opened workspace path in application preferences only; do not use preferences as a second content store.

### File operations and recovery

Implement a workspace repository that validates paths and metadata before modifying files. Write changes to a temporary file in the same directory and replace the target atomically. Before overwriting a file changed since it was read, report a conflict and let the user reload rather than silently discarding external edits.

Deleting an item moves its Markdown file and item assets into a uniquely identified Trash entry that records the original relative paths. Deleting a category moves its whole category folder into Trash. Restore returns content to its original path and reports a conflict if that destination is occupied; permanent deletion is a separate explicit action.

### Interactive HTML previews

Render HTML previews in a dedicated Qt WebEngine view with JavaScript enabled, no application bridge, and no direct file-URL access. Serve the preview and explicitly associated local assets through a restricted preview origin; deny access to unrelated workspace paths and prevent navigation from silently leaving that origin. Open external links only through an explicit user action in the system browser.

This retains interaction for developer prototypes while reducing the impact of untrusted scripts. The preview must not share privileged application objects or writable workspace access.

### Validation and error handling

Parse category and item files independently so one malformed file does not prevent other valid categories from loading. Show the path and reason for parse or I/O errors, preserve the original file, and never replace invalid content with defaults. Refresh or reopen the workspace to pick up edits made outside the app; do not silently overwrite such edits.

## Risks / Trade-offs

- [Markdown can be edited externally while the app is open] -> Compare the on-disk version before writes, surface conflicts, and offer reload; provide an explicit workspace refresh.
- [Front matter or folder conventions can drift] -> Validate required fields, report invalid files without mutation, and document the format as part of the capability.
- [HTML previews may contain harmful scripts] -> Use an isolated WebEngine context, a restricted asset origin, no app bridge, and no direct filesystem access.
- [Adding Qt WebEngine increases application size and packaging complexity] -> Keep the preview component optional at runtime and verify the desktop package includes the required WebEngine modules.
- [Trash can grow indefinitely] -> Provide explicit permanent deletion and make Trash visible and manageable.

## Migration Plan

There is no existing application or data format to migrate. Create the initial workspace structure only when the user selects an empty folder; do not rewrite or adopt arbitrary Markdown files automatically. Future format changes must preserve stable IDs and provide an explicit migration or compatibility path before changing existing workspaces.

## Open Questions

None that block the initial implementation. The fixed priority labels and folder conventions are initial defaults and can be revisited before implementation if needed.
