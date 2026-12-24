# 12.2.0 PTR 71601 · матрица SecretCapability

Сравнение с [12.1.7.71586](matrix.md). Версия исходников [a8c7d24](https://github.com/Gethe/wow-ui-source/tree/a8c7d2407d7189ef471eba5a8b6057f14c15d174/Interface/AddOns). Сборка PTR 71569 отличается. Проверенный на ней файл TOC версии m103 объявляет Interface 120107. До проверки загрузки в игре не обещай совместимость клиента. Ветка PTR меняется.

## Отдельная ветка 71569 · Quantity

У [c774b44](https://github.com/Gethe/wow-ui-source/tree/c774b44/Interface/AddOns/Blizzard_APIDocumentationGenerated) ещё Enum.SecretTag.Quantity. [Индекс 71569](api-71569.tsv) содержит 37 SecretReturnTags, 3 SecretTags и 12 SecretArgumentsRequiredTags. Для AllowedWhenTaintedIfTagged сверь метку источника и приёмника. Не применяй матрицу битов 71601. hassecrettag помечена AllowedWhenUntainted. Наличие UnitPredictedPowerCost не различает эти два билда.

- Для полосы подходит [тот же пример ярости](../assets/rage-71601-init.lua) по аннотациям. UnitPower и UnitPowerMax возвращают Quantity. StatusBar:SetValue, SetMinMaxValues и ColorCurve:Evaluate требуют Quantity, SetStatusBarColor допускает секретные аргументы. Для [прогноза](../assets/prediction-probe.lua) действует тот же предикат.
- Для Barkskin на 71569 используй [вариант 71586](../assets/cooldown-alpha-init.lua) с публичной числовой кривой внутри EvaluateRemainingDuration и SetAlpha региона. У GetRemainingDuration на 71569 не объявлен Quantity для отдельного Evaluate. Не бери alpha-71601-init.lua. Уточнение границы времени Pandemic через ApproximatelyEqual появилось позже.
- Настройки редактора ниже общие. Для остальных цепочек сверяй конкретную строку в индексе 71569 и [исходники 71569](https://github.com/Gethe/wow-ui-source/tree/c774b44/Interface/AddOns). Дальнейшие аннотации относятся к 71601.

## Режимы PvE

Читай [обе таблицы 71586](matrix.md) целиком для контекстов и исключений. На 71601 базовые предикаты для аур, CD, HP, ресурса, кастов и счётчика сохраняются. Здесь уточнения и новые источники. С = планировать как секретное, О = обычное по аннотации, У = зависит от источника. Заклинания без особой маркировки, публичные аргументы, существующий ресурс игрока. С не разрешает сравнение, расчёт, выбор клона, сортировку, звук или изменение show по содержимому. Даже когда значение О, проверяй доступность объекта и отсутствие результата.

| В бою | Мир | М+ пак | М+ босс | Рейд треш | Рейд босс |
|---|---|---|---|---|---|
| Ярость и HP, включая процент | С | С | С | С | С |
| Максимум ярости / максимум HP игрока | У / О | У / О | У / О | У / О | У / О |
| Цена по публичному ID / прогноз текущего каста для секретной ярости | О / С | О / С | О / С | О / С | О / С |
| Контекстная аура, время CD, число зарядов | С | С | С | С | С |
| Свой успешный spellID / чужой | О / С | О / С | О / С | О / С | О / С |
| UNIT_COMBAT.amount, числа сессии DamageMeter | С | С | С | С | С |
| UnitInRange, GetRaidTargetIndex | С | С | С | С | С |

| Вне личного боя | Мир | До/после ключа | М+ между паками | Рейд между пулами | Идёт Encounter |
|---|---|---|---|---|---|
| Ярость, HP, прогноз закрытого ресурса | С | С | С | С | С |
| Контекстная аура, время CD, число зарядов | О | О | С | О | С |
| Сессия DamageMeter при снятом Combat, без проверки вложенных полей | О | О | О | О | О |
| UnitInRange, GetRaidTargetIndex | С | С | С | С | С |

Для аур и CD проверь Combat, Encounter, ChallengeMode и PvP, затем NeverSecret / AlwaysSecret для конкретного ID. При отсутствии доступа к юниту запрос может ничего не вернуть. Для ресурса проверь C_Secrets.GetPowerTypeSecrecy, ShouldUnitPowerBeSecret и ShouldUnitPowerMaxBeSecret независимо. У типа NeverSecret ярость может быть открыта, общего обещания для всех форм нет. Для прогнозов отдельное правило ниже. Map, InCombatLockdown и доступ к фрейму независимы. Не определяй ограничения только по GetInstanceInfo или PLAYER_REGEN_ENABLED.

## От источника к виджету

1. Найди функцию, затем структуру и поле в [индексе 71601](api-71601.tsv). У методов сверяй класс по Source. Сначала проверь предикаты, доступ к таблице и issecretvalue до сравнений с nil. Не индексируй закрытую таблицу. NeverSecret конкретного поля не открывает его родителя.
2. Если значение закрыто, посмотри SecretCaps и SecretCapsPolicy результата. Для приёмника проверь SecretArguments, SecretArgumentsRequiredCaps и SecretRequiredCaps параметра. AllowedWhenTainted позволяет передавать секрет с подходящими правами из обычной ВА. AllowedWhenUntainted не даёт такого обещания. NotAllowed запрещает секретный аргумент. Учитывай NeverSecret параметров и SecretArgumentsAddAspect, после записи обратное чтение может быть закрыто.
3. Если передача не подтверждена, оставь нейтральное оформление, пропусти эффект или отдай отображение штатному виджету. Отсутствие аннотации не доказывает ни запрет, ни поддержку. Не используй pcall/xpcall в sandbox.

| Бит | Источник с подходящей аннотацией | Приёмник |
|---|---|---|
| Scalar 2 | UnitPower, UnitPowerMax, UnitPowerMissing, UnitHealth, currentCharges, DurationObject:GetRemainingDuration() | StatusBar:SetValue, SetMinMaxValues, ColorCurve:Evaluate, Texture:SetDesaturation |
| Index 4 | GetRaidTargetIndex | Texture:SetSpriteSheetCell, только cell. Размеры и сетка публичны |
| Format 8 | UnitPower, UnitHealth, GetRaidTargetIndex, числа DamageMeter | C_Intl.FormatNumber, BreakUpLargeNumbers, соответствующий числовой форматтер |
| Toggle 16 | UnitInRange, EncounterWarningInfo.isDeadly | Region:SetAlphaFromBoolean, Cooldown:SetDrawSwipe, C_CurveUtil.EvaluateColorValueFromBoolean |
| Color 32 | ColorCurve:Evaluate, C_CurveUtil.EvaluateColorFromBoolean, GetAuraDispelTypeColor при выполнении условий | SetVertexColor, SetAlpha, SetStatusBarColor, SetTextColor |
| Asset 64 | C_Spell.GetSpellTexture, EncounterWarningInfo.iconFileID, DamageMeterCombatSource.specIconID | Texture:SetTexture, SetAtlas при совпадении типа |

Правила вывода прав по именам аннотаций. RequiresNoSecretArgs (196 полей) — используй публичные аргументы. RequiresQualifiedArgs (3) — входные секреты должны подходить приёмнику. Unconditional (19) — объявленные права без такого условия, результат может быть публичным. ReducedBySecretArgs (1, числовая Curve:Evaluate) — секретные входы могут сузить набор. Не считай, что результат наследует все права. Enum.SecretCapability задаёт маску, не тип данных. hasallsecretcaps и hasanysecretcaps описаны как проверки всех или любого бита только для секретов. У обеих SecretArguments = AllowedWhenUntainted, поэтому не полагайся на них в пользовательском коде. secretwrapwithcaps оставляет уже секретный аргумент неизменным. Не пытайся добавить ему права. Обычный issecretvalue не определяет допустимый виджет.

## Примеры для редактора

Для двух первых примеров создай отдельные Empty, Load Druid → Guardian. Actions → On Init = содержимое соответствующего файла. On Show = `if aura_env.start then aura_env.start() end`. On Hide и On Unload = `if aura_env.stop then aura_env.stop() end`. Родитель управляет видимостью независимо от секретных данных. Шаг обновления 0,1 с. Один активный таймер на показанный регион.

- [Ярость](../assets/rage-71601-init.lua), 220×14, штатный триггер формы медведя. Значения в обычных единицах UnitPower, граница 40 демонстрационная. SetValue получает Scalar. Публичная ступенчатая ColorCurve:Evaluate получает то же число и даёт Color. Скрытый максимум передаётся только в SetMinMaxValues. Для динамической цены используй [costFor](../assets/spell-cost-init.lua) из [MainX](mainx.md), перестраивай кривую только по открытой смене цены. При нуле цвет готовности постоянный, при неизвестной цене нейтральный. Не называй цвет подтверждением каста.
- [Barkskin](../assets/alpha-71601-init.lua), 32×32, штатный триггер CD 22812 на восстановлении, игнорировать GCD. Время из GetRemainingDuration проходит через цветовую кривую. Альфа видима при 0,001 ≤ t < 5. При отсутствии объекта гаснет. Числовой результат EvaluateRemainingDuration не имеет обещанного Color.
- [Проверка прогноза](../assets/prediction-probe.lua), Text → Custom → TSU → Event(s), текст %n. События PLAYER_ENTERING_WORLD UNIT_SPELLCAST_START:player UNIT_SPELLCAST_STOP:player UNIT_SPELLCAST_INTERRUPTED:player UNIT_POWER_UPDATE:player ADDON_RESTRICTION_STATE_CHANGED. O — число, S — секрет, дефис — нет числа. На 71586 скрывается. Для проверки на заклинании с временем произнесения замени Rage на его ресурс. OPTIONS демонстрационный.

Фрагменты для уже созданных виджетов и валидных публичных аргументов:

~~~lua
local inRange = UnitInRange("party1")
rangeMark:SetAlphaFromBoolean(inRange, 1, .2)
local icon = C_Spell.GetSpellTexture(192081)
ironfur:SetTexture(icon)
local hp = UnitHealthPercent("player", false)
hpBar:SetMinMaxValues(0, 1)
hpBar:SetValue(hp)
~~~

UnitInRange применяй к существующему члену группы. Второй результат checkedRange тоже закрыт, тусклый маркер не доказывает выход за радиус. Для текстур используй известное заклинание. Пример Index для гарантированно переданного номера — marker:SetSpriteSheetCell(cell, 4, 4). У GetRaidTargetIndex результат nilable. Не проверяй закрытый индекс через if, не передавай возможный nil без проверенного контракта, для неопределённого случая оставь штатный маркер.

## Перенос с 71586

[Сравнение решений EllesmereUI, HUI, Mainx_Suite, Details и Platynator](xptr-addons.md) содержит готовые примеры и отличия от 71569.

- Для MainX и KiraUI не передавай секретный процент HP, результат числовой кривой или длительность напрямую в SetAlpha. Для UnitPowerPercent с необязательной кривой документация указывает Scalar и Format для общего результата. Не предполагай Color для перегрузки. Используй UnitPowerPercent с публичными аргументами без кривой → ColorCurve:Evaluate(percent) → GetRGBA → свой виджет. Не сохраняй секретные компоненты для сравнений в Conditions. У EvaluateUnpacked здесь нет явной гарантии Color для отдельных чисел.
- SetDesaturated, SetStatusBarDesaturated и Texture:SetSVG изменились на AllowedWhenUntainted. Для числовой степени обесцвечивания с Scalar используй SetDesaturation или SetStatusBarDesaturation. Asset сам по себе не разрешает SVG.
- Для DoT оставь [нативные слоты](kira.md). Изменились отложенные обновления, приостановка отображения, обработка границы Pandemic и отмена сигнала, появился фильтр hideOnPartyFrames. Не вызывай private mixin. Перепроверь смену цели, повторный показ, сброс таймера и геометрию coverage. Кнопка не даёт Lua доступ к числу целей.
- UnitPredictedPowerCost и UnitPowerAfterPredictedCost относятся только к текущему касту без поддержания (non-channeled). Если ресурс или каст закрыт, результат закрыт. Вне player/pet/vehicle всегда закрыт. Явных SecretCaps результата нет. Цена пересчитывается, для фиксированного прогноза бери снимок в начале. Без каста или соответствующей цены она равна нулю, остаток может быть отрицательным. Это не учёт фактических трат мгновенного Ironfur. Blizzard_PersonalResourceDisplay использует первый вызов в собственном контексте.
- C_Spell.GetSpellMaxApplications даёт статический максимум, GetSpellMaxCumulativeAuraApplications учитывает модификаторы. Ни один не показывает текущие стаки. Для метаданных доступны GetSpellMechanic и GetSpellDispelTypeInfo. SPELL_TEXT_UPDATE больше не приходит, SPELL_DATA_LOAD_RESULT синхронен внутри RequestLoadSpellData. Установи состояние до запроса, не повторяй запрос из его обработчика.
- Для боссов используй GetNumBossTokens при наличии, проверяй UnitExists. UnitFullName и UnitNameUnmodified перешли на SecretWhenUnitNameIdentityRestricted. Не переноси вывод на GUID. В CHAT_MSG_ADDON и CHAT_MSG_ADDON_LOGGED добавлен senderGUID. Проверяй C_ChatInfo.IsSendableAddonMessageType и правила каналов отдельно.
- Новые флаги объектов DenyTaintedAccessWhenCooldownsAreSecret и DenyTaintedAccessInCombatLockdown действуют на объекты, где выставлены. Не предполагай их у всех фреймов. У C_CooldownViewer.SetLayoutData появились HasRestrictions и autoReload, отслеживай COOLDOWN_VIEWER_DATA_SAVED без перезаписи раскладки.
- [Все изменения записей API](api-diff-71601.tsv) сгруппированы по файлу, типу и имени. Столбцы 71586 и 71601 — номера строк. + добавление, - удаление, ~ изменение. Учитывай переименования и переносы. [Все файлы интерфейса](ui-diff-71601.tsv) содержат пути и идентификаторы Git blob для двух версий, оценку числа изменённых строк и имена из изменённых фрагментов (эвристика, не список удалённых функций). Для точной семантики сверяй исходный Lua/XML, включая изменения вне API.

## Проверка

Офлайн проверены загрузчик m103 и Lua с имитацией числовых и цветовых секретов. В игре повтори [диагностику](matrix.md) во всех столбцах, включая смерть на боссе и паузу в ключе. Проверь 39/40 ярости, смену формы, перезагрузку, 5 с и завершение CD, повторное применение DoT. При ошибке прав отключай эффект, фиксируй билд, метод, тип объекта и режим без логирования секретного значения. Моки не подтверждают taint, работу GetRGBA с нативным Color, визуальную геометрию или загрузку устаревшего TOC.
