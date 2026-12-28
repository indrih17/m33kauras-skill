# Где проверять реализацию

> База 12.1.7. Для 12.2 сначала примени [матрицу 71601 и замены примеров](matrix-71601.md). Проверяй права результата и конкретного метода.

Для проверки возьми [исходники M33kAuras](https://github.com/m33shoq/M33kAuras), вики форка и выгрузку интерфейса нужной сборки WoW. Проверяй git log -1, git tag --points-at HEAD и актуальный remote. Для сравнения использовался 5.20.7-rg4-m101 (120105), [main m103](https://github.com/m33shoq/M33kAuras/tree/bdaff8c6d1c960bb2a7ac4bcd54ab24ac409320a) имеет 120107, midnight осталась на m85 вопреки README. В m103 изменились в том числе Loss of Control и обработка секретных значений иконки. Не переноси их возможности на m101 без проверки.

- Начни с [описания форка](https://github.com/m33shoq/M33kAuras/wiki/About-M33kAuras), [PR 8](https://github.com/m33shoq/M33kAuras/pull/8) даёт историю. Устаревшие страницы вики и зачёркнутые пункты сверяй с реализацией. В tests/README.md перечислены модели и пределы проверок, в tests/12.1.5-review.md есть пример сравнения версий. Внешние библиотеки поставляются по .pkgmeta.
- В M33kAuras/ проверь порядок TOC, Init и Compatibility, M33kAuras.lua (загрузка, состояния, действия), DefaultOptions, Types, Modernize. В M33kAurasOptions смотри ActionOptions, TriggerOptions и RegionOptions для реальных полей редактора. Templates содержит заготовки, ModelPaths содержит данные моделей, Archive обслуживает историю. Проверь имена файлов через поиск по ключу опции.
- Для штатного триггера найди его в Prototypes.lua, прочитай events, internal_events, init, args, test, store и подсказки Secret values. Генерация, подписки, очереди, отслеживание CD и вызов custom находятся в GenericTrigger.lua. Баффы идут через BuffTrigger2, таймлайн встреч через TimelineParser и соответствующие прототипы. Проверяй Conditions.lua отдельно.
- AuraEnvironment и AuraEnvironmentWrappedSystems определяют доступный Lua. TSUHelpers задаёт методы состояний. Secrets и DurationObject описывают адаптацию к клиенту. Проследи RegionTypes/RegionPrototype → конкретный регион → SubRegionTypes и BaseRegions. Поддержка у текста, маски, иконки и бара различна.

## Проверка патча

[Принцип Blizzard](https://worldofwarcraft.blizzard.com/en-gb/news/24246290/combat-philosophy-and-addon-disarmament-in-midnight) и [выгрузка интерфейса клиента 12.1.7.71586](https://github.com/Gethe/wow-ui-source/tree/1b7e7107d1f403ecbffa334516e711861f8eb15e/Interface/AddOns/Blizzard_APIDocumentationGenerated). Ищи Name и LiteralName в UnitDocumentation, UnitAuraDocumentation, SpellDocumentation, SpellSharedDocumentation, SecretPredicateAPIDocumentation, SecretPredicatesDocumentation и документации соответствующего виджета. Смотри SecretWhen*, SecretReturns, SecretArguments, HasRestrictions, Nilable, MayReturnNothing, поля вложенных структур. Разрешение передать секретный аргумент не даёт разрешения читать результат.

Сверка тегов Gethe по именам предикатов C_Secrets и аннотациям UnitPower/UnitPowerMax:
- 12.0.0 (65614) уже разделяет секретность ресурса и максимума, а также аур, кастов и CD.
- 12.0.1 (66220) добавляет ShouldUnitThreatStateBeSecret и ShouldUnitThreatValuesBeSecret.
- 12.0.5 (67602) добавляет CanCompareUnitTokens и ShouldUnitStatsBeSecret.
- В 12.0.7 (68887), 12.1.0 (69587), 12.1.5 (70340), 12.1.7 (71586) список этих предикатов стабилен. Оба флага UnitPower* присутствуют во всех семи версиях. Правила конкретных полей и серверная классификация могут меняться отдельно.

## Импорт

Сверь Transmission.lua → DisplayToString, CompressDisplay, TableToString и StringToTable. Для m101 и m103 контейнер имеет m="d", d=данные, v=1421 (2000 при вложенных подгруппах по TraverseSubGroups), s=versionString, isM33kAuras=true, c=массив потомков для группы. При v1421 аддон восстанавливает плоскую группу из c, у вложенных групп v2000 сохрани связи parent/controlledChildren. Проверь уникальность uid, порядок, internalVersion и обязательные поля по экспорту той же версии. Используй LibSerialize:SerializeEx с errorOnUnserializableType=false, C_EncodingUtil.CompressString с Enum.CompressionMethod.Deflate, LibDeflate:EncodeForPrint и префикс !WA:2!. Обрати цепочку и проверь данные и код без исполнения чужого Lua. Проверка сериализации не гарантирует импорт и отрисовку. При отсутствии валидного шаблона попробуй штатные defaults и схему той же версии, не выдумывай строку.
