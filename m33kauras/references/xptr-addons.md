# Аддоны _xptr_ · перенос в M33kAuras

Снимок клиента 12.2.0.71569. Проверены 79 каталогов, 2561 файл Lua, также XML и TOC. Поиск прямых имён Enum.SecretCapability, hasallsecretcaps, hasanysecretcaps, secretwrapwithcaps, SecretTag, hassecrettag, UnitPredictedPowerCost и UnitPowerAfterPredictedCost совпадений не дал. Это вывод о данном снимке, не о будущих версиях или строках импорта в WTF. Есть код под ограничения PTR без этих имён. [Матрица по билдам](matrix-71601.md) имеет приоритет над комментариями аддонов. У версии 71569 Quantity, у 71601 шесть масок. У закрытого поля нет универсального права на вывод.

## Два готовых примера на враждебной цели

Каждая ВА — отдельный Empty, загрузка Guardian, без клонов. В Actions → On Init вставь один из файлов. On Show — `if aura_env.start then aura_env.start() end`. On Hide и On Unload — `if aura_env.stop then aura_env.stop() end`. Trigger → Custom → Status → Event(s), события PLAYER_TARGET_CHANGED PLAYER_ENTERING_WORLD UNIT_FLAGS:target UNIT_FACTION:target. Без Untrigger, условий и динамического прогресса родителя. Отрисовкой управляет AuraContainer.

~~~lua
function(event)
    if event == "OPTIONS" then return false end
    local attack = UnitCanAttack("player", "target")
    if issecretvalue(attack) or not attack then return false end
    if aura_env.container then aura_env.container:UpdateAllAuras() end
    return true
end
~~~

### Mainx_Suite 1.4.2 · два эффекта на одном юните

[Индикатор Moonfire + Thrash](../assets/paired-dots-init.lua), 18×18. В Mainx_Suite/Modules/BleedTrackerModule.lua:38,432–500 на каждую подходящую табличку создаётся окно с обрезкой и группа своих Garrote 703 и Rupture 1943. Это отдельный аддон, см. также [пак MainX](mainx.md). В примере оставлена только текущая цель. Видимая область следует за размером региона до 1024×1024. Две внутренние ячейки с шагом 1028, группа смещена влево на один шаг. Первая ячейка за пределами окна, вторая заполняет его зелёным. Серый фон при 0 или 1 совпадении. Никакого числового счётчика в Lua. Кнопки создаются партиями заранее, число вызовов initializeFrame не равно числу эффектов.

Важно — это признак двух экземпляров, эквивалентный двум разным DoT только при одном экземпляре каждого ID от игрока. Стаки одного экземпляра не создают новую ячейку. Не используй при возможных дубликатах для утверждения о двух разных ID. Для раздельных таймеров возьми два независимых AddAuraSlot. Для количества целей с одним DoT см. [KiraUI](kira.md). Для nameplateN освобождай старое отображение на NAME_PLATE_UNIT_REMOVED и перепривязывай при добавлении. Не используй размеры, IsShown или обработчики родителя для вычислений по закрытому содержимому.

### HUI 3.6.3 и EllesmereUI 10.2.3 · полоса и стаки

[Thrash 192090](../assets/thrash-bar-init.lua), 160×20. HUI_CooldownManagerCustom/CooldownManagerCustomAuraBar.lua:57–58,365–366,460–461 связывает кнопку с полосой, текстом времени, числом применений и несколькими областями Pandemic. Полоса получает таймер через SetDurationBar. Не читай его назад, у привязанного StatusBar запрещён QueryTimerDuration. Подключай оформление в initializeFrame, пока кнопка доступна. Не меняй родителя привязанной текстуры. Окно обновления появится лишь если клиент поддерживает его для ауры.

Параметр showOne=false скрывает 0 и 1, от 2 показывает число. Вариант true выставляет минимум 1 для активной ауры, включая случай applications=0, как HUI/constants.lua:328–336. Это обозначение присутствия, а не утверждение о реальном числе стаков. EllesmereUI/EllesmereUI_AuraKit.lua:1301–1328 явно задаёт порог 2. Заявление комментария о единице по умолчанию не подтверждено кодом ApplyApplicationCount в Blizzard_CustomAuraButton.lua на 71586, 71569 и 71601. На всех трёх без formatter условие applications > 1. Передавай публичные правила в SetApplicationCount, не вызывай FormatNumber вручную с закрытым applications. При отсутствии фабрики остаётся штатное поведение. pcall из аддонов в sandbox недоступен.

## EllesmereUI · что меняется между сборками

- EllesmereUI_Lite.lua:19–72 определяет 12.2 по TOC с исключением Forever. Точный билд проверяй отдельно. Перед обращением к элементу CDM проверяй CanBeAccessedInContext. Его результат сам бывает закрыт. В EllesmereUICooldownManager.lua:111 и EUI_CDM_OwnDrawn.lua используются отложенное обновление и свои виджеты. При запрете не вызывай IsShown, GetPoint или методы детей. Сохрани только публичный ID, скрой собственный устаревший слой, повтори поиск и проверку на ADDON_RESTRICTION_STATE_CHANGED и PLAYER_REGEN_ENABLED. Не привязывай свой слой к закрытому объекту. Для отдельной иконки CD достаточно известного spellID.
- EllesmereUICdmTbbDecimals.lua:426–431 готовит нативное отображение даже в бою открытого мира. Не отключай его по признаку отсутствия инстанса. EUI_CDM_TotemSlots.lua:73–151 сопоставляет свой успешный каст и смену слота в окне 1 с. Совпадение эвристично, одновременные касты и несколько слотов дают неоднозначность. Не считай закрытый IsZero открытым фактом. В Mainx_Suite/Modules/DanceTrackerModule.lua:69–77 скрытая скорость подменена нулём для оценки длительности. Такой таймер помечай как оценочный.
- Для внешнего объекта с известным типом и собственной иконки используй независимые пути. Пример для On Init, повторный вызов refresh нужен на событиях CD. Не передавай секретный объект как аргумент.

~~~lua
aura_env.canReadFrame = function(frame)
    if issecretvalue(frame) or not frame or not frame.CanBeAccessedInContext then return false end
    local ok = frame:CanBeAccessedInContext()
    if issecretvalue(ok) then return false end
    return ok == true
end
aura_env.refreshCD = function(ownCooldown)
    local d = C_Spell.GetSpellCooldownDuration(22812, true)
    if d then ownCooldown:SetCooldownFromDurationObject(d, true)
    else ownCooldown:Clear() end
end
~~~

| Сигнал | 71569 | 71601 |
|---|---|---|
| Маркер прерывания | EllesmereUI.KickMarkerValues скрывает маркер при закрытых временах, Platynator 556 Display/CastBar.lua:13 отключает его | GetTotalDuration, GetElapsedDuration, GetRemainingDuration с обычными аргументами имеют Scalar. Отдельные бары возможны, разность секретных времён в Lua по-прежнему недоступна |
| Метка рейда | Не предполагай Quantity для GetRaidTargetIndex | Index для SetSpriteSheetCell при валидном номере. Учти nilable |
| Заряды и применения | Не передавай секретные currentCharges в бар без Quantity | SpellChargeInfo.currentCharges имеет Scalar и Format, у C_Spell.GetSpellCastCount нет такой гарантии. Стаки ауры передай SetApplicationCount |
| Обесцвечивание | EUI_CDM_HookTrinkets.lua:676–685 пропускает закрытый результат EvaluateRemainingDuration | Числовой результат с публичной кривой имеет Scalar для Texture:SetDesaturation. Для SetAlpha требуется Color |
| Скрытие по таймеру | В HUI_ActionBars/ActionBars.lua:1240 применяется числовая инверсия альфы | Для нулевой длительности есть IsZero → Toggle. Для порога по времени используй [цветовую кривую](../assets/alpha-71601-init.lua) |

Пример только для 71601. Подготовь кривую один раз в On Init, передавай собственную Texture и обычный дескриптор активного CD. На окончании обновляй по событию, вычисленный результат сам не тикает. IsZero проверяет длину всего интервала, не оставшееся время.

~~~lua
local ramp = C_CurveUtil.CreateCurve()
ramp:SetType(Enum.LuaCurveType.Step)
ramp:AddPoint(0, 0)
ramp:AddPoint(3, 1)
aura_env.paintCooldown = function(texture, duration)
    if not duration then
        texture:SetAlpha(0)
        texture:SetDesaturation(0)
        return
    end
    texture:SetAlphaFromBoolean(duration:IsZero(), 0, 1)
    texture:SetDesaturation(duration:EvaluateRemainingDuration(ramp))
end
~~~

## Details · остановка картинки в момент прерывания

[Функция freezeTimer](../assets/freeze-timer-init.lua) для On Init. Механизм Details/Libs/DF/unitframe_midnight.lua:1095–1106. Для своей полосы каста при старте сохрани обычный дескриптор длительности, переданный в SetTimerDuration. На UNIT_SPELLCAST_INTERRUPTED того же каста вызови функцию ниже. Сопоставляй только открытые идентификаторы. Не перепутай с новым кастом при позднем событии. При новом старте заново установи живой объект. При скрытии очисти ссылку и спрячь полосу.

~~~lua
if not aura_env.freezeTimer(aura_env.castBar, aura_env.liveDuration) then
    aura_env.castBar:Hide()
end
~~~

Копия DurationObject получает ручные часы со значением GetTime(). Это снимок для стандартной шкалы времени, исходный объект продолжает идти. Для обратной полосы передай третьим аргументом Enum.StatusBarTimerDirection.RemainingTime. Не используй на полосе SetDurationBar из Thrash, не восстанавливай SetValue через GetValue.

## Границы проверки

Офлайн проверены регистрация группы и слота, фильтры, обе настройки стаков, повторный запуск и копирование таймера. Lua-загрузчик настоящий, виджеты, права и время моделируются. В игре проверь по очереди ни одного DoT, каждый отдельно, оба, снятие одного, смену цели, набор и спад стаков, новое применение, прерывание и следующий каст. Повтори в бою мира, на паке и боссе М+, между паками, на треше и боссе рейда. Не утверждай, что отрисовка или доступ проверены в клиенте.
