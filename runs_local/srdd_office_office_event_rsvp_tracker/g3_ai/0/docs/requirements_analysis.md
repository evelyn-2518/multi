# Office Event RSVP Tracker Requirements Analysis

## User Stories

1. **As an event organizer, I want to create an event so that I can manage its RSVPs.**
2. **As an event organizer, I want to invite guests to an event so that I can track their responses.**
3. **As an event organizer, I want guests to respond to my invitations so that I can manage their attendance.**
4. **As an event organizer, I want to remove guests from an event so that I can update the RSVP list.**
5. **As an event organizer, I want to view the list of guests for an event so that I can see their responses.**
6. **As an event organizer, I want to get pending reminders for an event so that I can send reminders to guests.**
7. **As an event organizer, I want to generate an attendance report for an event so that I can analyze guest participation.**
8. **As an event organizer, I want to view upcoming events so that I can plan and manage them effectively.**
9. **As an event organizer, I want to get an attendance report via CLI so that I can quickly check event statistics.**

## Function Specifications

### `create_event(name: str, date: str) -> int`
- **Description**: Create an event and return its id (starting from 1 and incrementing).
- **Parameters**:
  - `name`: str - Name of the event (trimmed and not empty, date format `YYYY-MM-DD`).
- **Return**: int - Event id.
- **Exceptions**:
  - `ValueError`: If `name` is empty or `date` is invalid.

### `invite(event_id: int, email: str) -> bool`
- **Description**: Invite a guest to an event and set the status to "pending".
- **Parameters**:
  - `event_id`: int - Event id.
  - `email`: str - Guest's email (trimmed, lowercase, exactly one `@`).
- **Return**: bool - True if the guest was added, False if already invited.
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.
  - `ValueError`: If `email` is invalid.

### `respond(event_id: int, email: str, response: str) -> None`
- **Description**: Record a guest's response, overwriting previous responses.
- **Parameters**:
  - `event_id`: int - Event id.
  - `email`: str - Guest's email (trimmed, lowercase, exactly one `@`).
  - `response`: str - Response ("yes", "no", "maybe").
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.
  - `ValueError`: If `response` is invalid or `email` is not invited.

### `remove_guest(event_id: int, email: str) -> bool`
- **Description**: Remove a guest from an event.
- **Parameters**:
  - `event_id`: int - Event id.
  - `email`: str - Guest's email (trimmed, lowercase, exactly one `@`).
- **Return**: bool - True if the guest was removed, False if not.
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.

### `get_guests(event_id: int) -> list[dict]`
- **Description**: Return a list of guests for an event, sorted by email.
- **Parameters**:
  - `event_id`: int - Event id.
- **Return**: list[dict] - List of guests with email and status.
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.

### `pending_reminders(event_id: int) -> list[str]`
- **Description**: Return a list of emails for guests with pending or maybe responses.
- **Parameters**:
  - `event_id`: int - Event id.
- **Return**: list[str] - List of guest emails.
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.

### `attendance_report(event_id: int) -> dict`
- **Description**: Return an attendance report for an event.
- **Parameters**:
  - `event_id`: int - Event id.
- **Return**: dict - Attendance report with invited, yes, no, maybe, pending, and response rate.
- **Exceptions**:
  - `KeyError`: If `event_id` does not exist.

### `upcoming_events(today: str) -> list[dict]`
- **Description**: Return upcoming events on or after a given date.
- **Parameters**:
  - `today`: str - Current date in format `YYYY-MM-DD`.
- **Return**: list[dict] - List of upcoming events with id, name, and date.
- **Exceptions**:
  - `ValueError`: If `today` is invalid.

### CLI: `python main.py report <event_id>`
- **Description**: Print the attendance report for a given event in JSON format.
- **Parameters**:
  - `<event_id>`: Event id.
- **Exceptions**:
  - Error message to standard error if event does not exist or parameter is invalid.
