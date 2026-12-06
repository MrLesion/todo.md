# Spec Delta

## Purpose

Provides a local, portable workspace for organizing developer tasks and ideas as Markdown files, with a desktop interface for browsing and updating them.

## ADDED Requirements

### Requirement: User-selected Markdown workspace
The application SHALL use a folder selected by the user as the source of truth for categories, items, and their referenced assets.

#### Scenario: Initialize a new workspace
- **WHEN** the user selects an empty folder as a new workspace
- **THEN** the application creates initial Todo and Ideas categories in that folder

#### Scenario: Open an existing workspace
- **WHEN** the user selects a folder containing category folders
- **THEN** the application reads the category metadata and items from that folder without requiring a separate database

### Requirement: Typed category management
The application SHALL represent each category as a folder containing a Markdown metadata file with its title, description, and built-in type, and SHALL allow users to create categories of the supported types.

#### Scenario: Create a category
- **WHEN** the user creates a category with a title, description, and supported type
- **THEN** the application creates the category folder and persists its metadata in a Markdown file

#### Scenario: Load a category
- **WHEN** the application opens a workspace with a valid category metadata file
- **THEN** the category appears in the left-side category list and its type determines the available item fields and views

### Requirement: Workflow item metadata and states
The application SHALL store each workflow item as a Markdown file with structured metadata for title, description, priority, links, people, notes, DevOps task ID, and status.

#### Scenario: Create and reload a workflow item
- **WHEN** the user creates a workflow item and later reopens its workspace
- **THEN** the item and all supported metadata are read from and persisted to its Markdown file

#### Scenario: Apply a workflow status
- **WHEN** a workflow item is assigned a status
- **THEN** its status is one of Not started, In progress, In test, or Completed

#### Scenario: Store a DevOps task reference
- **WHEN** the user enters a DevOps task ID on a workflow item
- **THEN** the ID is stored as a reference without requiring a connection to a DevOps service

### Requirement: Idea content and attachments
The application SHALL store idea items as Markdown files and support associated links, images, and HTML preview files in the workspace.

#### Scenario: View idea content
- **WHEN** the user opens an idea item
- **THEN** the application displays its title, description, Markdown content, links, and available image or HTML previews

#### Scenario: Keep referenced assets with the workspace
- **WHEN** the user adds an image or HTML preview to an idea
- **THEN** the asset is stored in the workspace and remains available when the workspace is reopened

### Requirement: Isolated interactive HTML previews
The application SHALL allow JavaScript in HTML previews while preventing preview content from accessing application privileges or files outside its explicitly provided preview assets.

#### Scenario: Interact with an HTML preview
- **WHEN** the user opens an HTML preview containing JavaScript
- **THEN** the preview's page interactions work in an isolated context without access to application commands or unrelated workspace files

### Requirement: List and kanban views
The application SHALL provide list and kanban views of workflow items, with kanban columns corresponding to the shared workflow statuses.

#### Scenario: Switch workflow views
- **WHEN** the user selects a workflow category and switches between list and kanban views
- **THEN** both views show the same items and their current status and priority

#### Scenario: Move an item to another status
- **WHEN** the user drags a workflow item to a different status target in either view
- **THEN** the item's status is updated in its Markdown file and remains updated after reopening the workspace

#### Scenario: Change item priority by dragging
- **WHEN** the user drags a workflow item to a different priority target in either view
- **THEN** the item's priority is updated in its Markdown file and remains updated after reopening the workspace

### Requirement: Recoverable deletion
The application SHALL move deleted categories, items, and their associated assets to a recoverable Trash within the workspace before permanent removal.

#### Scenario: Delete and restore an item
- **WHEN** the user deletes an item and then restores it from Trash
- **THEN** the item and its associated assets return to the workspace

#### Scenario: Permanently remove trashed content
- **WHEN** the user explicitly permanently deletes content from Trash
- **THEN** the application removes that content and its associated assets from the workspace

### Requirement: Report invalid workspace files safely
The application SHALL report unreadable or malformed category and item files without silently replacing or deleting their contents.

#### Scenario: Encounter malformed Markdown metadata
- **WHEN** the application encounters a category or item file it cannot parse
- **THEN** it identifies the affected file to the user and leaves the file unchanged
