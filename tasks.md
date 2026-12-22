# Tasks

KIOT Event Tracker, split into 22 tasks. Each task is one feature. Tasks 1 to 4 had a pull request (PR) each, tasks 5 to 13 share one, and tasks 14 to 20 share another, as Walter asked.

## How each task is done

1. Claude creates a branch from the latest `main`, named after the task.
2. Claude builds the feature with its tests, ticks the task in this file and opens a PR.
3. The checks run on GitHub, and Claude fixes any failures.
4. Walter reviews and merges. Claude never merges.
5. After the merge, Claude updates the copy in `D:\projects\kiot_event_tracker`. If the laptop is off, this waits until it is back online.

A task starts once the tasks it needs are merged. API keys, uploaded files and the database are never committed.

## Foundation

### 1. Set up the project

- [x] Done
- **Branch:** `feature/01-setup`
- **Needs:** nothing
- **Includes:**
  - FastAPI app that serves a Svelte page at `http://localhost:8000`
  - `.env.example` with every setting and no real keys
  - One PowerShell script that starts the app and opens the browser
  - The HTML prototype, kept in `prototype/` for reference
  - Automated checks on every PR: back-end tests, front-end type check and build
- **Done when:** The start script opens a working page, and the checks pass on GitHub.

### 2. Add the database and demo data

- [x] Done
- **Branch:** `feature/02-demo-data`
- **Needs:** task 1
- **Includes:**
  - All tables, the full-text index and the missing-files view, created by a migration
  - Nine departments, eight clubs, eleven categories and 28 people
  - 45 events covering every state, without files for now
  - `python -m app.seed --reset`, which backs up first
- **Done when:** A reset gives the same data every time, and tests show the database refuses bad data.

### 3. Choose who to sign in as

- [x] Done
- **Branch:** `feature/03-sign-in`
- **Needs:** task 2
- **Includes:**
  - Screen listing people by department, with HODs marked
  - Sign-in session, “Switch person” and sign out
  - The app refuses to start in demo mode on anything but `localhost`
- **Done when:** Any sample person can sign in, and the session ends after 12 hours.

### 4. Build the shared look and controls

- [x] Done
- **Branch:** `feature/04-design-system`
- **Needs:** task 1
- **Includes:**
  - Logo colours, Nunito, and light and dark mode that follows the laptop at first
  - Buttons with icons and hover movements
  - Modal that becomes a bottom drawer on mobile, messages and tooltips
  - Header with the college logo
- **Done when:** Both themes meet the contrast minimum, and reduced motion stops all movement.

## Events

### 5. Show events on the home screen

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 3, task 4
- **Includes:**
  - Upcoming and past events for faculty, and department events for HODs
  - “Sent to your HOD” and “Needs your action” sections
  - Event details in a modal, with its own link
- **Done when:** Each person sees exactly the events the rules allow.

### 6. Add and edit events

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 5
- **Includes:**
  - Form for title, dates, departments and clubs, with a box to add a new one
  - Editing, with category and venue
  - Clear message when two people edit the same event
  - Activity log
- **Done when:** A faculty member’s event waits for the HOD, and an HOD’s own event is approved at once.

### 7. Approve and send back events

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 6
- **Includes:**
  - Approve, send back with a reason, and send again
  - Withdraw, delete, and restore within 30 days
- **Done when:** Every approval rule is tested for each role.

### 8. Allocate the event team

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 7
- **Includes:**
  - HOD chooses the in-charge, together with approval or later
  - In-charge or HOD chooses members
  - Each person’s event count for the academic year
- **Done when:** An event goes from proposal to allocated team, and only the right people can change it.

### 9. Search, sort and filter events

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 5
- **Includes:**
  - Search and sort
  - Filters for academic year, faculty, department, club and category
  - Controls that stay at the top while scrolling
- **Done when:** Filters combine, and a copied link opens the same view.

### 10. Show the calendar

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 5
- **Includes:**
  - Month grid with events across their full dates
  - Academic year strip for jumping between months
  - Own events, department and all departments
  - List under the grid on mobile
- **Done when:** Multi-day events show correctly across weeks and months.

## Files

### 11. Add event files

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 8, task 9
- **Includes:**
  - Upload, open and remove circulars, profiles, attendance, reports and other files
  - Participant count for attendance
  - Added, missing, not due or not needed for each type
  - Missing-files filter and sort
  - Sample files, including six scanned images
- **Done when:** A past event shows exactly what is missing. Disguised and oversized files are refused.

### 12. Read text from files and scans

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 11
- **Includes:**
  - Background reading of PDF, Word, Excel and PowerPoint files
  - Tesseract for scans and images
  - Screen to check and correct scanned text
- **Done when:** The six sample scans are read, and unclear ones are marked “Check text”.

### 13. Record resource persons

- [x] Done
- **Branch:** `feature/05-13-events-and-files`
- **Needs:** task 11
- **Includes:**
  - Name, designation, organisation and type for each person
  - Confirming the details for an event
- **Done when:** Industry, academic, government and other speakers can be listed from the database.

## Assistant and reports

### 14. Search inside files

- [x] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 12
- **Includes:**
  - Passages indexed by keyword and by meaning
  - Best five passages with event, file and page
- **Done when:** Test phrases, including ones from scans, return the right file and page.

### 15. Answer questions with Groq

- [ ] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 13, task 14
- **Includes:**
  - Assistant on the right, or behind a button on mobile
  - Answers from events and files, with sources that open
  - Suggested details when a resource person profile is added
  - Attendance sheets kept out of anything sent to Groq
- **Still open:** Built and tested with a stand-in model. Score it with a real one, on Walter's laptop: `python -m app.score`.
- **Done when:** At least 18 of 20 agreed questions are right, with the right source.

### 16. Switch to local Ollama models

- [ ] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 15
- **Includes:**
  - Switch between Groq and Ollama, remembered for each person
  - List of installed models that support tools
  - Clear message when Ollama is not running
- **Still open:** Built and tested with a stand-in model. Score it with a real one, on Walter's laptop: `python -m app.score`.
- **Done when:** The 20 questions are scored on each local model, and nothing goes to Groq in Ollama mode.

### 17. Create reports

- [x] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 13
- **Includes:**
  - Reports page with conditions to choose
  - Results table with sources, and events that could not be checked
  - Save as Word and Excel, and run again
- **Done when:** The industry resource person report matches the known answer exactly.

### 18. Ask the assistant for reports

- [ ] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 16, task 17
- **Includes:**
  - Turn a question into conditions the person can change
  - Check file text for conditions such as “participants asked for a longer session”
  - Progress while files are checked
- **Still open:** Built and tested with a stand-in model. Score it with a real one, on Walter's laptop: `python -m app.score`.
- **Done when:** “Which events last semester had industry resource persons?” gives the right report.

### 19. Make changes through the assistant

- [x] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 8, task 16
- **Includes:**
  - Prepare an add, edit, delete, approval or team change
  - Card showing old and new values, with Approve and Reject
  - Edit first, for new events
- **Done when:** No assistant tool changes an event without an approval, and a double click applies once.

### 20. Add files through the assistant

- [x] Done
- **Branch:** `feature/14-20-assistant-and-reports`
- **Needs:** task 19
- **Includes:**
  - Attach a file in the chat
  - Card to confirm the event and file type
- **Done when:** A file attached in chat reaches the event only after approval.

## Finish

### 21. Back up and clean up

- [ ] Done
- **Branch:** `feature/21-backup`
- **Needs:** task 11
- **Includes:**
  - Daily backup of the database and files, keeping the last 14
  - Removal of expired sessions, unused attachments and events deleted over 30 days ago
- **Done when:** A backup is restored successfully.

### 22. Check accessibility and write the user guide

- [ ] Done
- **Branch:** `feature/22-finish`
- **Needs:** task 10, task 18, task 20, task 21
- **Includes:**
  - Keyboard, screen reader and small-screen fixes
  - Short guide with setup steps
- **Done when:** Every main task works by keyboard alone and at 360 pixels wide.
