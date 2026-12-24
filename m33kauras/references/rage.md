# Ярость Guardian

> База 12.1.7. Для 12.2 сначала примени [матрицу 71601 и замены примеров](matrix-71601.md). Проверяй права результата и конкретного метода.

Для полосы без вычислений выбери Progress Bar → Unit → Power, Player, Rage, автоматический прогресс, текст %p / %t. Отключи проверки количества, процента, дефицита и максимума. Load → Druid → Guardian. Для строгой проверки формы добавь вторым триггером Unit → Stance/Form/Aura → Bear Form, выбери All и источник данных первого триггера. В m101 используется индекс GetShapeshiftForm(), не подставляй ID заклинания вместо выбора в списке. Не фиксируй максимум в 100. В игровом клиенте m101 при 120107 проверь, что аддон вообще загружен.

## Доступ к данным

Enum.PowerType.Rage = 1. UnitPower("player", rage) и UnitPowerMax("player", rage) без третьего аргумента дают отображаемые единицы. Не смешивай их с raw (true). UnitPowerType показывает активный ресурс. Для строгой проверки формы выбери именно Bear Form, поскольку сама специализация не гарантирует форму.

Проверка из чата в форме медведя, отдельно вне боя, в бою и в нужном контенте. Печатаются только классификация и флаги, никогда количество:

~~~lua
/run local r=Enum.PowerType.Rage;print(C_Secrets.GetPowerTypeSecrecy(r),C_Secrets.ShouldUnitPowerBeSecret("player",r),C_Secrets.ShouldUnitPowerMaxBeSecret("player",r))
/run local r=Enum.PowerType.Rage;print(issecretvalue(UnitPower("player",r)),issecretvalue(UnitPowerMax("player",r)))
~~~

Первый вывод содержит базовый класс (0 NeverSecret, 1 AlwaysSecret, 2 ContextuallySecret) и текущие предикаты. Второй показывает фактическую закрытость двух результатов. Аннотация SecretWhenUnitPowerRestricted сама по себе не устанавливает класс Rage. Проверяй сами значения при каждом вычислении. UnitPowerMissing и UnitPowerPercent с CurveConstants.ScaleTo100 тоже могут быть закрыты.

## Полоса и последнее чистое изменение

[Поле Custom Trigger](../assets/guardian-rage.lua) вставляется целиком, без return перед function. Progress Bar, Load Druid → Guardian, Custom → Trigger State Updater → Event(s), счётчик выключен. Прогресс Automatic, текст %p / %t и отдельно %n. Вне активной ярости скрывается. При необходимости задай строгую форму дополнительно. Других действий и Untrigger нет.

~~~
UNIT_POWER_FREQUENT:player UNIT_MAXPOWER:player UNIT_DISPLAYPOWER:player UPDATE_SHAPESHIFT_FORM PLAYER_ENTERING_WORLD PLAYER_SPECIALIZATION_CHANGED PLAYER_REGEN_ENABLED PLAYER_REGEN_DISABLED ADDON_RESTRICTION_STATE_CHANGED M33_GUARDIAN_RAGE_REFRESH
~~~

STATUS задаёт базу. %n показывает разницу до следующего релевантного обновления, включая сброс на повторном значении. При закрытом текущем количестве остаётся только отображение, при закрытом максимуме и доступном текущем дельта возможна. После разрыва первый доступный замер начинает новый ряд. При смене формы, максимума, загрузки и границы боя начинай заново. OPTIONS использует фиктивные данные. Адресный refresh фильтруется по aura_env.id.

UNIT_POWER_FREQUENT и UNIT_POWER_UPDATE передают unitTarget и строку powerType, без суммы или источника. Подписывайся на один поток для расчёта. 50 → 35 даёт −15. При одновременных +25 и −40 выйдет то же число. Кап, затухание, возвраты и пакетирование мешают восстановить полный приход и расход. Суммы положительных и отрицательных дельт подписывай соответственно. Не приписывай результат ближайшему Ironfur или Maul.

## Стоимость

C_Spell.GetSpellPowerCost(spellID) для проверенного ID может вернуть nil или несколько строк. Проверь доступность таблицы, элементов и нужных полей. Для type == Enum.PowerType.Rage учитывай requiredAuraID == 0 либо hasRequiredAura. cost включает опциональную часть, minCost означает обязательную. Учитывай costPerSec, costPercent и возможную бесплатность. Не подменяй nil нулём. Встроенный Show Cost использует GenericTrigger.lua → GetSpellCost для текущего каста. Мгновенная трата может туда не попасть. UNIT_SPELLCAST_SUCCEEDED:player даёт факт успешного каста, не чек списания. Различай оценку, моментальный остаток и подтверждённую операцию.

Проверка в игре — войти в медведя, набрать ярость, потратить её, выйти из формы и вернуться, повторить в бою и ключе, открыть и закрыть /wa. Сверить полосу с Blizzard, отсутствие старой дельты после переходов и ошибок secret value. Для порогового оповещения скрывай старую подсветку при потере доступа. Открытая фиксированная метка на шкале допустима, если её позицию можно задать без чтения секретного максимума.


Для цвета при 40 ярости используй [пример Druid_Guardian_Rage с ColorCurve](color-curve.md). Порог в единицах и процентная отметка расходятся при максимуме, отличном от 100.
Для учёта числа успешных кастов отдельно от списаний см. [Guardian и SpiritCounter](kira.md). Для стоимости и окраски см. [MainX](mainx.md).
