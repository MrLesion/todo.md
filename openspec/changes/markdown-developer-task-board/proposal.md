# Proposal

## Why

Developers need a lightweight way to organize work and ideas without putting the source data behind a separate database or service. A local, file-backed desktop app makes tasks portable and inspectable while providing a more usable list and kanban experience than editing Markdown directly.

## What Changes

- Add a Python desktop application for managing a user-selected Markdown workspace.
- Support user-created categories with built-in workflow and ideas types, and provide Todo and Ideas as initial categories.
- Manage workflow items with shared statuses, priorities, descriptions, links, people, notes, and DevOps task ID references.
- Manage idea items with Markdown content and referenced images or HTML previews.
- Provide list and kanban views with drag-and-drop for workflow status and priority changes.
- Keep Markdown files and workspace folders as the source of truth; move deleted content to recoverable Trash.
- Keep DevOps task IDs as references; do not add service integration or synchronization.

## Capabilities

### New Capabilities

- `markdown-task-workspace`: File-backed categories and items, workspace operations, and desktop list/kanban interactions.

### Modified Capabilities

None.

## Impact

- New Python desktop application and UI dependencies (PySide6/Qt is the proposed framework).
- New on-disk workspace conventions for category metadata, item Markdown, attachments, and recoverable deletions.
- No remote service, database, or DevOps API integration.
