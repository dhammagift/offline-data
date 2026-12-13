# Задание: сверить английский перевод Танисаро (22 сутты) с текущей версией на dhammatalks.org

## Что это и зачем
На сайте dhamma.gift английский перевод Ṭhānissaro Bhikkhu показан строка в строку с пали.
Наш текст взят из старой выгрузки. На dhammatalks.org сейчас местами более новая редакция:
фраза написана иначе, или у нас стоит сокращение «…», а на сайте фраза полностью.
Нужно найти такие места в 22 суттах ниже и предложить замену. Сами файлы НЕ правь,
верни таблицу (формат ниже). Её проверит и внесёт другой исполнитель.

## Жёсткие правила
1. Ни одно слово перевода не выбрасывается. Если на dhammatalks текст длиннее, добавляешь.
   Если короче, НЕ удаляешь, а пишешь в комментарии «на сайте короче» и оставляешь как есть.
2. Каждая строка перевода стоит на своей строке пали (ключ вида `mn12:12.1`). Новая фраза
   ставится на ту строку пали, которой она соответствует по смыслу. Не сдвигай соседние строки.
3. Текст берёшь с dhammatalks.org дословно: те же слова, пунктуация, кавычки “ ” ‘ ’, «&».
   Ничего не переводишь и не «улучшаешь» сам.
4. Сноски, примечания в скобках, «[ DN 2 ]» и т. п. внутри строк не трогаешь: пусть остаются.
5. Заголовки разделов (строки вида «The Four Jhānas», «Abandoning the Hindrances») НЕ добавляешь.
   Если заголовок на сайте попал внутрь фразы, это не расхождение.
6. Сокращение «…» у нас против полного текста на сайте: это расхождение, предлагай полный текст
   ровно для этой строки пали (не больше).
7. Если не уверен, к какой строке пали относится фраза, ставь в комментарий «?» и не гадай.

## Где что лежит
- Наш перевод (JSON, ключ = строка пали, значение = английский текст): ссылки в таблице.
- Пали той же сутты (Mahāsaṅgīti, те же ключи): ссылки в таблице.
- Источник: страница на dhammatalks.org (ссылка в таблице).
- Подсказки, где уже замечены расхождения (не полный список, проверь всю сутту):
  https://raw.githubusercontent.com/dhammagift/offline-data/main/forAI/thanissaro_update_hints.txt

| сутта | наш перевод | пали | dhammatalks |
|---|---|---|---|
| dn11 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/dn/dn11_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/dn/dn11_root-pli-ms.json) | https://www.dhammatalks.org/suttas/DN/DN11.html |
| dn22 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/dn/dn22_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/dn/dn22_root-pli-ms.json) | https://www.dhammatalks.org/suttas/DN/DN22.html |
| mn9 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/mn/mn9_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/mn/mn9_root-pli-ms.json) | https://www.dhammatalks.org/suttas/MN/MN9.html |
| mn12 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/mn/mn12_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/mn/mn12_root-pli-ms.json) | https://www.dhammatalks.org/suttas/MN/MN12.html |
| mn18 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/mn/mn18_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/mn/mn18_root-pli-ms.json) | https://www.dhammatalks.org/suttas/MN/MN18.html |
| mn77 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/mn/mn77_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/mn/mn77_root-pli-ms.json) | https://www.dhammatalks.org/suttas/MN/MN77.html |
| mn141 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/mn/mn141_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/mn/mn141_root-pli-ms.json) | https://www.dhammatalks.org/suttas/MN/MN141.html |
| sn35.97 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/sn/sn35/sn35.97_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/sn/sn35/sn35.97_root-pli-ms.json) | https://www.dhammatalks.org/suttas/SN/SN35_97.html |
| sn35.99 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/sn/sn35/sn35.99_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/sn/sn35/sn35.99_root-pli-ms.json) | https://www.dhammatalks.org/suttas/SN/SN35_99.html |
| sn35.109 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/sn/sn35/sn35.109_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/sn/sn35/sn35.109_root-pli-ms.json) | https://www.dhammatalks.org/suttas/SN/SN35_109.html |
| sn35.110 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/sn/sn35/sn35.110_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/sn/sn35/sn35.110_root-pli-ms.json) | https://www.dhammatalks.org/suttas/SN/SN35_110.html |
| sn35.117 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/sn/sn35/sn35.117_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/sn/sn35/sn35.117_root-pli-ms.json) | https://www.dhammatalks.org/suttas/SN/SN35_117.html |
| an3.47 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an3/an3.47_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an3/an3.47_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN3_47.html |
| an4.102 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an4/an4.102_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an4/an4.102_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN4_102.html |
| an5.265-271 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an5/an5.265-271_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an5/an5.265-271_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN5_254.html |
| an6.55 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an6/an6.55_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an6/an6.55_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN6_55.html |
| an7.51 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an7/an7.51_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an7/an7.51_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN7_48.html |
| an7.52 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an7/an7.52_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an7/an7.52_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN7_49.html |
| an7.54 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an7/an7.54_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an7/an7.54_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN7_51.html |
| an7.74 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an7/an7.74_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an7/an7.74_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN7_70.html |
| an8.54 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an8/an8.54_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an8/an8.54_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN8_54.html |
| an10.29 | [json](https://raw.githubusercontent.com/dhammagift/offline-data/main/dhammagift/translation/en_other/sutta/an/an10/an10.29_translation-en-thanissaro.json) | [pali](https://raw.githubusercontent.com/suttacentral/bilara-data/published/root/pli/ms/sutta/an/an10/an10.29_root-pli-ms.json) | https://www.dhammatalks.org/suttas/AN/AN10_29.html |

## Как работать (по каждой сутте)
1. Открой наш JSON и страницу dhammatalks. Иди по строкам нашего JSON по порядку ключей.
2. Для каждой строки найди ту же фразу на сайте. Если совпадает, пропускай.
3. Если отличается (слова, пропущенная часть, «…» вместо полного текста), запиши строку в таблицу.
4. Если на сайте есть фраза, которой у нас нет ни в одной строке, найди строку пали, которой
   она соответствует (смотри пали той же сутты), и запиши. Если такая строка пали у нас пустая,
   ставь фразу на неё. Если не пустая, допиши в конец этой строки.

## Что вернуть
Одну таблицу TSV (через табуляцию), без пропусков, по суттам по порядку:

сегмент	было (наш текст целиком)	стало (предлагаемый текст строки целиком)	цитата с dhammatalks	комментарий

- «стало» пишешь целиком, как должна выглядеть вся строка после правки.
- В конце: сколько сутт проверено, сколько строк предложено, какие сутты расхождений не имеют.
- Сомнительные места не пропускай, а помечай «?» в комментарии.

## Пример
mn12:12.1	“Then again, the Tathāgata discerns, as it has come to be, the paths of practice leading to every destination.	“Then again, the Tathāgata discerns, as they have come to be, the paths of practice leading to every destination.	“Then again, the Tathāgata discerns, as they have come to be, the paths of practice leading to every destination.	новая редакция: it → they
