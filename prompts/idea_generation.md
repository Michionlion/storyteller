Generate exactly 3 distinct story ideas. Each idea must be a complete story bible with all required fields.

Return ONLY a JSON array with exactly 3 objects. Use this exact structure:

```json
[
  {
    "title": "string — story title",
    "logline": "string — one sentence describing the core story and stakes",
    "genre": "string — primary genre (e.g. Fantasy, Science Fiction, Thriller, Horror, Literary Fiction)",
    "tone": "string — emotional register (e.g. dark, hopeful, gritty, comedic, epic, intimate, bittersweet)",
    "setting": "string — time period and world description (2-3 sentences)",
    "world_details": [
      { "name": "string", "description": "string — 1-2 sentences" }
    ],
    "characters": [
      {
        "name": "string",
        "role": "string — protagonist, antagonist, or supporting",
        "description": "string — physical appearance and personality (2 sentences)",
        "motivation": "string — what drives them (1 sentence)",
        "arc": "string — how they change over the story (1 sentence)",
        "voice_notes": "string — how they speak, speech quirks (1 sentence)"
      }
    ],
    "central_conflict": "string — the main conflict driving the story (2-3 sentences)",
    "stakes": "string — what happens if the protagonist fails (1-2 sentences)",
    "themes": ["string", "string"],
    "story_structure": "string — narrative structure (e.g. three-act, hero's journey, in medias res)",
    "chapter_count": 10,
    "act_breakdown": [
      "string — brief description of Act 1",
      "string — brief description of Act 2",
      "string — brief description of Act 3"
    ]
  }
]
```

Requirements:
- The 3 ideas must be DIFFERENT genres or settings — no two should feel similar.
- Include 2-4 world_details per story.
- Include 2-4 characters per story (at least one protagonist and one antagonist or rival).
- chapter_count must be between 8 and 12.
- Make each logline specific and compelling — avoid vague phrases.
- Wrap the JSON in ```json ... ``` fences.
