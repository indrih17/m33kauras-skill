# Матрица доступа M33kAuras • Retail 12.1.7 (71586)

> База 12.1.7. Для 12.2 сначала примени [матрицу 71601 и замены примеров](matrix-71601.md). Проверяй права результата и конкретного метода.

Для решения «можно ли сравнить, посчитать, дать сигнал или выбрать клон в Lua». Основа — метаданные клиента, обычный игрок PvE, публичные аргументы и существующие юниты. Это прогноз по правилам API. В клиенте этой сборки сценарии не измерялись. На другой сборке перепроверь аннотации. При расхождении для текущего вызова доверяй фактической доступности.

**О** — обычное значение по контракту или нет метки секретности для этого вызова. **С** — считать закрытым для вычислений. **У** — зависит от поля, типа ресурса, юнита или предиката ниже. **—** — нет такого источника в пользовательском триггере. Открытость не гарантирует возврат данных. Закрытое число иногда можно передавать напрямую подходящему виджету.

## В бою

Для контекстных заклинаний без индивидуальных исключений. Под «боссом» подразумевается активный Encounter, под ключом — незавершённый ChallengeMode.

| Что получает ВА | Мир | М+ пак | М+ босс | Рейд треш | Рейд босс |
|---|:---:|:---:|:---:|:---:|:---:|
| Тип ресурса, форма, факт боя, смерть игрока | О | О | О | О | О |
| Текущая ярость, процент и дефицит медведя¹ | С | С | С | С | С |
| Максимум ярости игрока¹ | У | У | У | У | У |
| Готовая сумма изменения в UNIT_POWER_FREQUENT или списания за каст | — | — | — | — | — |
| Стоимость по известному ID, IsSpellUsable и insufficientPower | О | О | О | О | О |
| Текущие HP, %, недостающие HP, абсорбы, входящий хил | С | С | С | С | С |
| Максимум HP игрока / NPC без контроля игрока | О / С | О / С | О / С | О / С | О / С |
| Контекстная аура, ID, стаки, числовое время² | С | С | С | С | С |
| Аура NeverSecret по точному ID при доступе к юниту | О | О | О | О | О |
| CD startTime, duration, currentCharges, GetSpellCastCount² | С | С | С | С | С |
| CD isActive, isEnabled, заряды maxCharges и isActive | О | О | О | О | О |
| spellID успешного каста игрока или его питомца² | О | О | О | О | О |
| spellID каста другого участника или NPC² | С | С | С | С | С |
| castBarID, если передан | О | О | О | О | О |
| Штатная подсветка Spell Activation Overlay | О | О | О | О | О |
| Armor, UnitStat, GetHaste, GetCombatRating | У | У | У | У | У |
| Статус угрозы / точное значение угрозы | У | У | У | У | У |
| UnitGUID и UnitName цели | У | У | У | У | У |
| UnitInRange, GetRaidTargetIndex | С | С | С | С | С |
| IsSpellInRange для валидного заклинания и цели | О | О | О | О | О |
| Числа сессии C_DamageMeter по ID или типу³ | С | С | С | С | С |
| CLEU, SPELL_ENERGIZE и журнал списаний | — | — | — | — | — |

## Вне личного боя

Проверь, что Combat действительно снят. Выход из боя, смерть, отпускание духа и вайп сами по себе не доказывают завершение Encounter или ChallengeMode.

| Данные | Мир | Данж до/после ключа | М+ между паками | Рейд между пулами | Энкаунтер продолжается |
|---|:---:|:---:|:---:|:---:|:---:|
| Контекстные ауры, обычные CD и заряды² | О | О | С | О | С |
| Текущие HP, абсорбы, ярость¹ | С | С | С | С | С |
| Максимум HP игрока / максимум ярости¹ | О / У | О / У | О / У | О / У | О / У |
| Каст игрока / чужой каст² | О / С | О / С | О / С | О / С | О / С |
| isActive, maxCharges, IsSpellUsable | О | О | О | О | О |
| Статы, угроза, GUID | У | У | У | У | У |
| Числа сессии C_DamageMeter³ | О | О | О | О | О |
| Ограничение карты для сравнений составных токенов | обычно нет | У | У | У | У |
| CLEU и точное списание на каст | — | — | — | — | — |

После завершения ключа с оставшимися мобами применяй строку боевых правил, пока активен Combat. Если таймер истёк, проверь ChallengeMode отдельно. Правила босса действуют и при выходе конкретного игрока из боя, пока у него активен Encounter. В обычном мире проверь исключения карты, PvP и специальных событий.

### Как читать исключения

1. **Ресурс.** Для имеющегося у юнита типа UnitPower, UnitPowerPercent и UnitPowerMissing закрыты, если тип не NeverSecret. Это правило не зависит от Combat. Для Rage в форме медведя проектируй полосу для закрытого значения во всех клетках. Это консервативный вывод с учётом [стороннего замера основного ресурса в 12.1](https://github.com/claytonkimber/Wise/blob/main/AGENTS.md#self-resource-secrecy-121--measured-2026-08-31). Отдельного замера Guardian 71586 нет. Проверь GetPowerTypeSecrecy, ShouldUnitPowerBeSecret и issecretvalue результата. Если оба замера доступны без разрыва, допускается чистая дельта. UNIT_POWER_FREQUENT и UNIT_POWER_UPDATE передают только юнита и тип ресурса. C_Spell.IsSpellUsable(192081) даёт отдельный признак insufficientPower для Железного меха, но не показывает остаток, реальную трату или готовность по CD. Максимум у игрока обычно открыт при ContextuallySecret, закрыт при AlwaysSecret. У NPC обычно закрыт. Проверь ShouldUnitPowerMaxBeSecret отдельно. Вне формы чтение отсутствующего ресурса ничего не доказывает. [Разбор ярости и стоимости](rage.md).
2. **Способности.** Сначала проверь GetSpellAuraSecrecy, GetSpellCooldownSecrecy и GetSpellCastSecrecy независимо. NeverSecret и AlwaysSecret приоритетнее общего правила для соответствующего вида данных. Для контекстных аур, CD и тотемов достаточно любого активного Combat, Encounter, ChallengeMode, PvPMatch. Для каста важен владелец, даже вне боя. Перепроверь C_Secrets.ShouldSpellAuraBeSecret(id), ShouldSpellCooldownBeSecret(id), ShouldUnitSpellCastBeSecret(unit,id). В UNIT_AURA сам updateInfo может быть закрыт. GetUnitAuraBySpellID и GetPlayerAuraBySpellID требуют незакрытую ауру и могут ничего не вернуть. ID из UNIT_SPELLCAST_SUCCEEDED не сообщает расход. castBarID не является spellID. isOnGCD открыт, но доверять ему следует при SPELL_UPDATE_COOLDOWN. isActive у зарядов означает восстановление, не количество доступных зарядов.
3. **Счётчик.** У GetCombatSessionFromID/Type и GetCombatSessionSourceFromID/Type действует SecretWhenInCombat. После снятия Combat отдельно проверь поля источника. sourceGUID и name условные, specIconID закрыт, isLocalPlayer открыт. Это не журнал событий.
4. **Юниты.** Для UnitHealthMax применяй ShouldUnitHealthMaxBeSecret. Для имени и GUID проверь ShouldUnitIdentityBeSecret, состав группы, контроль игроком и всю цепочку токена. Перед UnitIsUnit проверь CanCompareUnitTokens и ShouldUnitComparisonBeSecret. На ограниченной карте составные токены вроде boss1target могут оставаться закрыты между пулами. Для агро начни с ShouldUnitThreatStateBeSecret и ShouldUnitThreatValuesBeSecret по конкретной паре. Статус player → boss1 обычно доступнее точных процентов. Не приравнивай nil к нулевой угрозе. Для статов используй ShouldUnitStatsBeSecret и фактическое поле. Не считай, что закрытый UnitInRange запрещает публичную проверку радиуса конкретного спелла.
5. **Дополнительные случаи.** В PvE у C_LossOfControl.GetActiveLossOfControlData детали закрыты и вне боя, количество проверяется отдельно. У Encounter Timeline закрой для вычислений помеченные данные события, но поля id, source, duration и priority структуры EncounterTimelineEventInfo помечены NeverSecret. Это базовая длительность. Защищённые фреймы и действия проверяй через InCombatLockdown и правила самого объекта. Ограничения Map и Chat независимы от снятия боя.

## Проверка на персонаже

В /wa создай временный Text → Custom → Trigger State Updater → Event(s), без счётчика, текст %n. Вставь [функцию диагностики](../assets/context-probe.lua) и строку событий:

~~~
PLAYER_ENTERING_WORLD PLAYER_REGEN_DISABLED PLAYER_REGEN_ENABLED ADDON_RESTRICTION_STATE_CHANGED ENCOUNTER_START ENCOUNTER_END CHALLENGE_MODE_START CHALLENGE_MODE_COMPLETED CHALLENGE_MODE_RESET UPDATE_SHAPESHIFT_FORM UNIT_DISPLAYPOWER:player M33_CONTEXT_READ M33_CONTEXT_NOW
~~~

Закрой настройки. Принудительный снимок — /run M33kAuras.ScanEvents("M33_CONTEXT_NOW"). Проверяй в форме медведя, в том числе во время активного CD. Для проверки конкретной пары укажи публичные ID spell и buff в коде. Исходно оба запроса проверяют 192081. Предикат доступности ауры не подтверждает наличие баффа.

C/E/K/Map означают Combat, Encounter, ChallengeMode, Map. Lock — lockdown. 1/0 означает да/нет для флага или предиката secret. Для фактических полей O означает открыто, S закрыто, - отсутствует, ? неизвестно. Для usable/low показана доступность двух ответов, а не их значения. Никаких боевых чисел в отчёте. Показывается последний снимок, без автоматической записи на диск. Снимай после перехода состояния, перед боем, на паке, на боссе, после боя и после завершения ключа. Записывай сборку, режим, форму и ID вместе с результатом.

Во время ADDON_RESTRICTION_STATE_CHANGED вызов IsAddOnRestrictionActive возвращает false. Отложи повторное чтение на следующий кадр. Для обычной ВА сразу сбрось кэш, затем перепроверь исходные данные в самом обработчике каждого релевантного события. Не переноси вывод одного замера на все заклинания.

## Основания

[Предикаты](https://github.com/Gethe/wow-ui-source/blob/12.1.7/Interface/AddOns/Blizzard_APIDocumentationGenerated/SecretPredicatesDocumentation.lua), [режимы](https://github.com/Gethe/wow-ui-source/blob/12.1.7/Interface/AddOns/Blizzard_APIDocumentationGenerated/RestrictedActionsConstantsDocumentation.lua), [Unit](https://github.com/Gethe/wow-ui-source/blob/12.1.7/Interface/AddOns/Blizzard_APIDocumentationGenerated/UnitDocumentation.lua), [CD и заряды](https://github.com/Gethe/wow-ui-source/blob/12.1.7/Interface/AddOns/Blizzard_APIDocumentationGenerated/SpellSharedDocumentation.lua). В [индексе помеченных API](api-71586.tsv) ищи точное имя, затем структуру результата и исходную строку в Blizzard_APIDocumentationGenerated. В Fields включены и аргументы, и возвращаемые поля. HasRestrictions не означает автоматически SecretReturns. Отсутствие записи не доказывает доступность.

Секретность вычислений не исключает [нативные слоты и покрытие DoT](kira.md), [визуальные пороги CD](mainx.md) и [цвет по ресурсу](color-curve.md). Перед переносом проверь [sandbox](sandbox.md).
