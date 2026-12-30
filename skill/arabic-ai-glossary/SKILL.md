---
name: arabic-ai-glossary
description: Use the Arabic names for AI and data terms from SDAIA's published Data & AI Glossary (1,440 terms) whenever writing, translating, summarizing or reviewing Arabic content about AI, data or machine learning — posts, scripts, slides, articles, captions. Made by Reem Alyami (@curiousreem).
---

# Arabic AI Glossary

This skill keeps Arabic AI content consistent with the **Data & AI Glossary (معجم البيانات والذكاء الاصطناعي)** published by the Saudi Data & AI Authority (SDAIA). It ships the glossary as `glossary.csv` (1,440 entries: English term, abbreviation, Arabic term, English and Arabic definitions, cross-references, alternative names, page number) and a lookup script.

## When to use it

Any time Arabic text names an AI, data or ML concept, such as Prompt, LLM, fine-tuning, agent, embedding or bias. It applies to drafting from scratch, translating English sources, and checking someone else's Arabic draft.

## How to use it

1. **Never read the whole CSV into context.** It is ~470 KB. Use the script, which prints only the matching rows:
   ```bash
   python3 scripts/lookup.py "prompt engineering" LLM "تعلم الآلة"
   python3 scripts/lookup.py --defs "fine tuning"          # with definitions
   python3 scripts/lookup.py --scan source.txt             # every glossary term found in an English text
   ```
   The script accepts English, abbreviations or Arabic, and ignores diacritics and أ/إ/آ, ة/ه and ى/ي differences. It needs Python 3 and nothing else.

2. **Use the Arabic term exactly as the glossary writes it**, including its wording, e.g. «تعلُّم الآلة», not «تعلم آلي»; «أمر» for Prompt; «هلوسة الذكاء الاصطناعي». Keep the glossary's diacritics where they prevent misreading (تعلُّم، مُدْخَلات).

3. **Cross-references:** if an entry says "See …" (for example Neural Network → Artificial Neural Network), the main entry's Arabic term is the preferred name. Use it, and mention the alternative only if it helps the reader.

4. **First mention:** write the Arabic term followed by the English in parentheses once, e.g. «توليد مُعَزَّز بالاسترجاع (RAG)». After that, use the Arabic alone.

5. **Definitions:** to explain a term to a general audience, start from the glossary's Arabic definition and simplify it. Don't contradict it.

6. **Not in the glossary?** Say the term isn't in the SDAIA glossary. Don't present your own translation as official; label it as a suggested translation. Do the same if a match is only partial (a related, broader or narrower term).

7. **Reviewing a draft:** list each AI term that differs from the glossary, showing the draft's wording, the SDAIA wording and the page number, so the author can verify it.

## Source and credit

Based on SDAIA's Data & AI Glossary (معجم البيانات والذكاء الاصطناعي), third edition. All rights belong to SDAIA: https://sdaia.gov.sa/ar/MediaCenter/KnowledgeCenter/ResearchLibrary/SDAIAPublications15.pdf

When content relies heavily on the glossary, credit it: «المصدر: معجم البيانات والذكاء الاصطناعي — سدايا».

Made by Reem Alyami · إعداد: ريم اليامي (@curiousreem) · https://reemalyami.github.io/arabic-ai-glossary/
