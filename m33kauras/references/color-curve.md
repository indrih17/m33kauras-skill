# Пороговый цвет при секретном ресурсе

> База 12.1.7. Для 12.2 сначала примени [матрицу 71601 и замены примеров](matrix-71601.md). Проверяй права результата и конкретного метода.

Пример из пользовательского экспорта Druid_Guardian → Druid_Guardian_Rage, версия 1.0.33, M33kAuras m101. Используй для визуальной индикации порогов даже тогда, когда в [матрице](matrix.md) текущий ресурс помечен С. Сначала раздели заполнение, цвет и логику ВА.

## Как устроен оригинал

**Заполнение.** Первый триггер Custom → TSU получает UNIT_POWER_UPDATE:player, отбрасывает другие powerToken и отдаёт UnitPower("player", 1) и UnitPowerMax("player", 1) прямо в state.value и state.total с progressType="static". Значение также продублировано в energy. Это не делает его открытым. В RegionTypes/AuraBar.lua m101 ищи UpdateValue → SetProgressSecret → UseSecretMask. Прозрачный нативный StatusBar получает SetMinMaxValues и SetValue, его текстура задаёт границы маски fgMaskSecret. Сглаживание выполняет клиент. Делить текущее количество на максимум в Lua не требуется.

**Цвет.** В Actions → On Init функция aura_env.UpdateCurveLogic выбирает настройки по индексу специализации. У Guardian spec3Threshold=40, spec3ColorLow=#C41F3B, spec3ColorHigh=#FF0000. Ниже фрагмент построения из экспорта. absT, maxE, cLow и cHigh уже заданы. Применяй арифметику только при открытом положительном maxE.

~~~lua
local curve = C_CurveUtil.CreateColorCurve()
local t = math.max(0, math.min(1, absT / maxE))
curve:SetType(Enum.LuaCurveType.Step)
local tLow = math.max(0, t - 0.0001)
curve:AddPoint(0.0, CreateColor(cLow[1], cLow[2], cLow[3], cLow[4] or 1))
curve:AddPoint(tLow, CreateColor(cLow[1], cLow[2], cLow[3], cLow[4] or 1))
curve:AddPoint(t, CreateColor(cHigh[1], cHigh[2], cHigh[3], cHigh[4] or 1))
curve:AddPoint(1.0, CreateColor(cHigh[1], cHigh[2], cHigh[3], cHigh[4] or 1))
aura_env.activeCurve = curve
~~~

В TSU после получения region = aura_env.region и fg = region.bar.fg выполняется ключевая часть:

~~~lua
local colorResult = UnitPowerPercent("player", 1, true, aura_env.activeCurve)
local r, g, b, a = colorResult:GetRGBA()
fg:SetVertexColor(r, g, b, a)
region.color_r = r
region.color_g = g
region.color_b = b
~~~

Третий аргумент true означает unmodified. Четвёртый передаёт объект кривой. Процент на входе кривой нормирован от 0 до 1. Клиент сам подбирает цвет. Каналы RGBA могут оставаться секретными. Передавай их непосредственно в поддерживаемый метод отображения. Не сравнивай их, не читай обратно из текстуры и не превращай в ключ, условие, звук, событие или счётчик трат. Открытый максимум позволяет вычислить координату порога, но не текущее значение. Числовой UnitPowerPercent без кривой и CurveConstants.ScaleTo100 не заменяют ColorCurve.

**Обновления.** Второй триггер вызывает UpdateCurveLogic при смене специализации, талантов, конфигурации, входе в мир и UNIT_MAXPOWER, затем возвращает false. Третий проверяет форму. Комбинация оригинала — t[1] and t[3]. В оригинале есть риск сравнения maxE с 0 до проверки секретности. После перестройки кривой цвет может ждать следующего события ресурса.

## Готовый вариант для новой ВА

[TSU для вставки](../assets/guardian-rage-color.lua) объединяет обновление кривой и окраску. Создай одну Progress Bar без клонов, градиента и конкурирующих условий или анимаций цвета. Load → Druid → Guardian. Первый триггер Custom → Trigger State Updater → Event(s), счётчик выключен. Вставь функцию целиком. События:

~~~
UNIT_POWER_UPDATE:player UNIT_MAXPOWER:player UNIT_DISPLAYPOWER:player UPDATE_SHAPESHIFT_FORM PLAYER_ENTERING_WORLD PLAYER_TALENT_UPDATE TRAIT_CONFIG_UPDATED PLAYER_SPECIALIZATION_CHANGED
~~~

Второй триггер Unit → Stance/Form/Aura → Bear Form. Выбери All, данные первого триггера, прогресс Automatic, текст %p. On Init и Untrigger не нужны. В этом варианте порог и цвета постоянны. Если вынесешь их в настройки, инвалидируй кэш и при их изменении. Не создавай кривую на каждый тик.

- При закрытом максимуме пример оставляет заполнение и красит полосу в нейтральный серый. Он не подставляет 100. Если пользователь хочет именно 40%, можно задать t=0.40 независимо от максимума и убрать ветвления, основанные на максимуме, из построения кривой.
- Белая отметка в оригинале задана как AtPercent 40. При максимуме 100 она совпадает с порогом. При 120 отметка стоит на 48, а цвет должен меняться на 40 (t=1/3). Для абсолютного порога используй Tick → AtValue 40 при поддерживаемом диапазоне. Для нескольких границ добавляй упорядоченные пары точек по тем же правилам без дубликатов.
- region.bar.fg и region.color_* относятся к реализации AuraBar m101. Перед переносом на другой регион или версию проверь путь перерисовки. Не подменяй механику вызовом обычной числовой Condition.
- В клиенте проверь 39 → 40 → 41 и обратно, смену максимума, форму, закрытие /wa и повторное отображение в бою М+ и рейда. Учитывай дробную ярость и округление %p. При true у UnitPowerPercent переход может визуально расходиться с округлённым текстом. Моки не доказывают нативную интерполяцию и обработку секретных каналов.

Для сверки в Blizzard_APIDocumentationGenerated сборки 71586 ищи UnitPowerPercent в UnitDocumentation.lua, CreateColorCurve, LuaCurveType.Step и SetVertexColor с SecretArguments="AllowedWhenTainted". Для конкретной версии форка проверь также SubRegionTypes/Tick.lua.
Для адаптации порога под стоимость Ironfur и готового фрагмента замены см. [динамическую стоимость MainX](mainx.md).
