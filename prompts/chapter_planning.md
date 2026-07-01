You are given a story bible. Create a detailed chapter-by-chapter outline.

Return ONLY a JSON array with one object per chapter. Use this exact structure:

```json
[
  {
    "number": 1,
    "title": "string — chapter title",
    "summary": "string — 2-3 sentences describing what happens in this chapter",
    "key_events": [
      "string — a specific plot event that must happen",
      "string — another specific plot event"
    ],
    "character_focus": ["string — character name"],
    "tone": "string — emotional tone of this chapter",
    "setting_details": "string — where and when this chapter takes place",
    "ends_with": "string — how the chapter ends (cliffhanger, revelation, quiet resolution, new goal, etc.)"
  }
]
```

Requirements:
- Create EXACTLY the number of chapters specified in chapter_count from the story bible.
- key_events must have 3-5 entries per chapter — be specific, not vague.
- Every character from the story bible must appear in at least one chapter's character_focus.
- The arc breakdown from the story bible must be reflected: early chapters establish, middle chapters complicate, final chapters resolve.
- Each chapter must flow logically from the one before it.
- Wrap the JSON in ```json ... ``` fences.

THE STORY BIBLE IS PROVIDED ABOVE THESE INSTRUCTIONS.
