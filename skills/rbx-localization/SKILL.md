---
name: rbx-localization
description: Translate a Roblox game - automatic text capture and translation, localization tables, Translator and FormatByKey for dynamic text, numbers and dates, localized images, UI that survives longer text. Use for "vertalen", "translate my game", "localization", "meertalig", "text not translating", "dynamic text translation", "Spanish/Portuguese players".
---

# Localization

Most of a game's text can be translated without code. Code is needed only for text you build at runtime.

## Order of work

1. **Let Roblox capture and translate static text.** In Creator Hub's localization settings turn on automatic text capture and automatic translation for the target languages. Automatic translation fills blank entries only and has quotas; manual entries always win. Details and current quotas: `https://create.roblox.com/docs/production/localization/automatic-translations`.
2. **Make the UI survive translation**: no fixed-width labels; `AutomaticSize` or `TextScaled` with a `UITextSizeConstraint`; expect text 30-40% longer; no text baked into images; do not build sentences by concatenating translated fragments (word order differs per language).
3. **Translate dynamic text with keys and parameters**, not by concatenation: one localization-table entry with a key and a format string such as "{playerName} bought {count:int} items", then `Translator:FormatByKey(key, args)`.
4. **Review the important strings by hand**: the game's name and description, the tutorial, purchase prompts. Machine translation of a pun or an item name is where it goes wrong.

## In code

```lua
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")

local ok, translator = pcall(function()
	return LocalizationService:GetTranslatorForPlayerAsync(Players.LocalPlayer)
end)

local function text(key: string, args: { [string]: any }?): string
	if ok then
		local success, result = pcall(translator.FormatByKey, translator, key, args)
		if success then
			return result
		end
	end
	return key -- visible fallback: a missing key should be noticed, not hidden
end
```

- `GetTranslatorForPlayerAsync` yields and can fail: always `pcall`, and keep working with source text when it does. Run it on the client for that player's UI.
- Server-generated text shown to one player (system messages): send the **key and arguments** to the client and format there, instead of sending an English sentence.
- `Translator:Translate(object, sourceText)` looks a source string up with its context; prefer keys for anything dynamic.
- Automatic translation of a GUI subtree can be switched off with `AutoLocalize = false` (player names, codes, numbers that must not be touched) and pointed at a specific table with `RootLocalizationTable`.
- Numbers, currency and dates: format per locale (the format-string specifiers and `DateTime:FormatLocalTime`), do not hand-build "1,000.50".
- Player-written text is never put in the localization table.

## Verify

`rbx_api.py verify Translator:FormatByKey LocalizationService:GetTranslatorForPlayerAsync` confirms the calls. Test in Studio with the language emulation settings and a pseudo-long language (German or Portuguese) to find overflow; with the Studio MCP take `screen_capture`s of each screen in two languages. Then `../rbx-write-code/references/anti-slop.md`.
