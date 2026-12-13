# Office Event RSVP Tracker Data Model

## JSON Structure

### events.json

The `events.json` file contains an array of events, each with the following structure:

```json
[
  {
    "id": 1,
    "name": "Event Name",
    "date": "2023-10-01"
  },
  {
    "id": 2,
    "name": "Another Event",
    "date": "2023-10-02"
  }
]
```

### attendees.json

The `attendees.json` file contains an array of attendees, each with the following structure:

```json
[
  {
    "event_id": 1,
    "email": "guest1@example.com",
    "status": "pending"
  },
  {
    "event_id": 1,
    "email": "guest2@example.com",
    "status": "yes"
  }
]
```
