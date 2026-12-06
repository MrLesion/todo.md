# Markdown workspace format

The selected workspace is the only source of truth for categories, items, and assets. The application stores content under `categories/` and keeps each item in its category folder.

```text
workspace/
  categories/
    todo/
      category.md
      6a61224c-3923-4f90-b2ab-078b0ac42c01.md
      assets/
        6a61224c-3923-4f90-b2ab-078b0ac42c01/
          screenshot.png
          prototype.html
  .trash/
```

Category folder names are stable slugs. Item filenames use stable UUIDs rather than titles, so changing a title does not change an item's identity. Asset references in item metadata are relative to the category folder.

## Category metadata

Each category folder contains one `category.md`. Its YAML front matter contains the stable UUID, title, and one built-in type: `workflow` or `ideas`. The Markdown body contains the category description.

```markdown
---
id: 337b3a43-1dd9-4ad0-9cb8-2f74abec2c45
title: Todo
type: workflow
---

Current work for the developer.
```

## Workflow items

Workflow item front matter contains the UUID, title, status, priority, links, people, and optional DevOps task ID. Status must be `Not started`, `In progress`, `In test`, or `Completed`. Priority is `Low`, `Medium`, or `High`. The body uses `## Description` and `## Notes` sections.

```markdown
---
id: 6a61224c-3923-4f90-b2ab-078b0ac42c01
title: Ship the search page
status: In progress
priority: High
links:
  - https://example.invalid/design
people:
  - Ada
devops_task_id: "DEV-42"
---

## Description

Implement the agreed search-page layout.

## Notes

Check keyboard navigation before review.
```

## Idea items

Idea item front matter contains the UUID, title, links, and relative asset paths. The body uses `## Description` and `## Content`; content may include Markdown and references to images or HTML previews.

```markdown
---
id: 2b7ec31a-a669-4b1f-adc2-f5bc5e4d7b26
title: Guided onboarding
links:
  - https://example.invalid/notes
assets:
  - assets/2b7ec31a-a669-4b1f-adc2-f5bc5e4d7b26/screenshot.png
  - assets/2b7ec31a-a669-4b1f-adc2-f5bc5e4d7b26/prototype.html
---

## Description

A shorter first-run experience.

## Content

Show a checklist beside the first project screen.
```

## Editing and safety

These files are ordinary UTF-8 Markdown and may be inspected or edited outside the app. Refresh the workspace to load external edits. If a file changes after the app reads it, the app must detect the conflict before writing rather than silently overwrite the external version. Invalid files should be reported and left untouched.

Deleted items and categories are moved into `.trash/` for recovery. Permanent deletion is a separate user action.

HTML previews may run JavaScript for prototype interactions, but are displayed in an isolated preview context without application commands or access to unrelated workspace files.
