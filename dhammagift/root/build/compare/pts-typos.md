# Ошибки цифрового PTS (GRETIL): что исправлять у нас

Цифровой текст PTS (ввод Dhammakaya на GRETIL) местами читает не так, как напечатано. Каждое место сверено глазами
со сканом печатного издания на archive.org. Исправление вносится в `pts-scan.json` (`words`: строка, слово в цифровом
тексте, слово в печати, где) и перечисляется здесь. Сборка (`pts_scan()`, `build_editions.py`) заменяет слово один раз;
если слова больше нет, пишет об этом.

Печать оставлена как напечатана, вместе с её собственными опечатками. Исправляется только то, что исказила оцифровка.

## A. Исправлено (2026-12-31)

Повод: список «Altered initial consonant or first vowel (misprint in the digital text)»: `bukkhaṃ` (PTS SN IV 21),
`ḍukkhaṃ` (PTS Mil 196), `sukkhaṃ` (PTS Thī 510). Во всех трёх местах в печати `dukkhaṃ`.

| цифровой PTS | печать | строка | печатное издание, скан |
|---|---|---|---|
| `bukkhaṃ` | `dukkhaṃ` | sn35.29:1.6 | SN IV с. 21 (Feer 1894), archive.org/details/in.ernet.dli.2015.195930, PDF с. 38 |
| `upajjati` | `uppajjati` | sn35.29:1.6 | там же |
| `ḍukkhaṃ,` | `dukkhaṃ,` | mil5.4.5:4.2 | Mil с. 196 (Trenckner 1880), archive.org/details/milindapahobeing00tren, PDF с. 208 |
| `sukkhaṃ` | `dukkhaṃ` | thig16.1:63.1 | Thī 510, с. 173 (Pischel 1883), archive.org/details/in.ernet.dli.2015.343998, PDF с. 190 |

### Оставлено как есть

| печать | где | почему |
|---|---|---|
| `sukkham vā dukkham vā` (`sukkham` вместо `sukham`) | sn35.29:1.6, SN IV с. 21 | опечатка самой печати, цифровой текст её повторяет |

## B. Не проверено

Из того же списка: SR MN I 239 `dakkhā` (mn36:9.5), BJT Thī 36 `dikkha` (thig2.9:2.1), BJT Th 731 `mukkhā`
(thag16.2:6.4). Это не PTS; бумажные SR и BJT не сверялись.
