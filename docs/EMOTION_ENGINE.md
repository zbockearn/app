# Emotion Intelligence Engine

The Emotion Intelligence Engine is a studio-layer system that analyzes scripts before official CosyVoice2 generation. It never modifies or replaces the official backend. Emotion metadata is converted into prompt-engineering instructions and lightweight controls that are passed through the studio adapter.

## Capabilities

- Automatic emotion detection from keywords, context, punctuation, capitalization, dialogue, narration, questions, commands, exclamations, pauses, and transitions.
- Supported emotions include Neutral, Happy, Joyful, Excited, Very Excited, Energetic, Sad, Depressed, Emotional, Calm, Relaxed, Soft, Warm, Friendly, Serious, Professional, Documentary, Podcast, Teacher, Storytelling, Narrator, Conversation, News, Motivational, Inspirational, Advertisement, Suspense, Horror, Mysterious, Romantic, Funny, Sarcastic, Angry, Fear, Hopeful, Confident, Sympathetic, Curious, Surprised, Urgent, and Emergency.
- Speaking styles include Podcast, Audiobook, Teacher, Storytelling, YouTube, YouTube Shorts, Commercial, Advertisement, News Reader, Motivational Speaker, Sports Commentator, Documentary, Conversation, Interview, Customer Support, Meditation, Prayer, Children Story, Movie Trailer, Anime Style, and Gaming Streamer.
- Multilingual hints support English, Hindi, Urdu, Roman Urdu, Roman Hindi, Arabic script, and mixed-language scripts.
- Smart prosody metadata covers pauses, pitch, rhythm, sentence endings, question tone, breathing, speed, stress, word emphasis, dialogue pacing, and narration pacing.
- Results are cached under `cache/emotion` so repeated analysis does not noticeably affect generation time.

## T4 GPU Policy

The performance optimizer is configured for the requested NVIDIA T4 profile. Non-T4 GPUs are treated conservatively and do not receive aggressive acceleration settings.
