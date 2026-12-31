# Translation prompt

Copy the text below into a coding assistant with access to a clean public checkout. Replace the first line with your preferred language list. Work on one translation at a time.

```text
Target languages = Traditional Chinese (Hong Kong, zh-HK), Simplified Chinese (zh-CN), Japanese (ja), Korean (ko), Spanish (es), French (fr), German (de).

Translate the public Audio Hub README. Use the root English README.md as the only source of project facts. Read LICENSE to check meaning. Do not read local settings, logs, backups or user files.

1. For each requested language, write README.<language-code>.md in the repository root. Start with a link back to README.md. Keep the same section order, tables and warnings. Use clear, natural language that a first-time user can follow. Finish and check one file before starting the next.
2. Translate the prose and screenshot alt text. Preserve executable commands, fenced blocks, file paths, URLs, markup, configuration keys, product names, device endpoint names and UI labels exactly. You can explain an English UI label in the target language beside it. Check any translated heading anchors.
3. Keep the roles correct. Windows initiates the connection. Ubuntu owns the headset. Use Listen on for playback direction. One click starts the microphone without another dialog. The remembered destination can be Windows or a configured Mac. Include the reconnect, cancellation and Mac testing caveats. The Android example uses system Bluetooth. Keep experiments, untested devices and future plans clearly labelled.
4. Preserve every privacy warning, dependency restriction and license condition. Do not call this version OSI open source. Preserve the no-charge and public source requirements. Link to the unchanged English LICENSE. Do not translate or edit LICENSE itself.
5. Add a language selector with native language names to the English and completed translated files. Use relative links and include only files that exist. If .gitignore excludes the translations, add one exact exception per translated README. Do not broaden other rules.
6. Verify all local links, image paths, tables, code blocks and language links. Compare the number of sections and warnings with the English original. Report uncertainties instead of inventing details.

Do not modify application code, install anything, run setup commands, commit, push or publish. Return a short list of changed files and checks. If you have no filesystem access, return one complete Markdown file at a time and state the intended filename.
```
