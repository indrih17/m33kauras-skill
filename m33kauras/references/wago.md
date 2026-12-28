# Wago · практические примеры M33kAuras

Снимок [каталога](https://wago.io/search/imports/wow/m33kauras?q=) из 442 публикаций. Статически исследованы JSON 34 выбранных импортов, 1 588 объектов с группами. Не исполняй чужой код. Ни в одном выбранном импорте не обнаружено прямых обращений к SecretCapability. Адаптации ниже написаны отдельно. Проверь [различия билдов](matrix-71601.md) и [sandbox](sandbox.md). Условия открытия данных не меняются от того, что импорт есть на Wago.

## Каст цели · важность и возможность прервать

[Nameplate Casts Group](https://wago.io/Ho6ET3hLE) применяет C_Spell.IsSpellImportant к ID каста и задаёт цвет и свечение. В 71601 IsSpellImportant принимает секретный spellIdentifier при AllowedWhenTainted, результат получает Toggle без условия. У notInterruptible при публичном unitToken тоже Toggle, но поле nilable. Это две разные характеристики. В оригинале есть проверки секретных полей, жёсткий индекс подрегиона и перебор 40 юнитов. Не переноси их.

[On Init для текущей цели](../assets/important-cast-init.lua) → Empty 80×16. On Show = `aura_env.start()`. On Hide и On Unload = `aura_env.stop()`. Trigger → Custom → Status → Event(s), без Untrigger. Оранжевый фон — важность по Blizzard, голубой край — запрет прерывания. Отсутствие края не гарантирует, что кик доступен. Видимость родителя не означает наличия каста. Для обычного каста флаг и ID стоят на местах 8/9, для канала 7/8.

~~~
PLAYER_ENTERING_WORLD PLAYER_TARGET_CHANGED UNIT_SPELLCAST_START:target UNIT_SPELLCAST_STOP:target UNIT_SPELLCAST_FAILED:target UNIT_SPELLCAST_INTERRUPTED:target UNIT_SPELLCAST_INTERRUPTIBLE:target UNIT_SPELLCAST_NOT_INTERRUPTIBLE:target UNIT_SPELLCAST_CHANNEL_START:target UNIT_SPELLCAST_CHANNEL_UPDATE:target UNIT_SPELLCAST_CHANNEL_STOP:target
~~~

~~~lua
function(event)
    if event == "OPTIONS" then return false end
    if aura_env.refresh then aura_env.refresh() end
    return UnitExists("target")
end
~~~

В М+ не превращай подсветку в Lua-условие, звук или автоназначение. Для привязки к фокусу см. [Focus Interrupt Icon](https://wago.io/CBkirVhe6). Учитывай смену фокуса, снятие и повторное использование таблички. Не ветвись по секретному UnitIsUnit, проверь ограничения Map. Для своей иконки надёжнее отдельный регион без защищённого якоря.

## Заряды и прогресс

[Secret additional progress](https://wago.io/A9ccx-NcJ) и [Ticks with secret progress](https://wago.io/G-sYHLUiT) от Mishoq показывают две разные возможности движка. У M33kAuras/RegionTypes/AuraBar.lua в UpdateAdditionalBars дополнительная полоса принимает DurationObject через SetTimerDuration. SubRegionTypes/Tick.lua обслуживает AtPercent, AtValue, AtMissingValue, ValueOffset и AtTimestamp. Для постоянной отметки половины выбери Tick → AtPercent → 50, не вычисляй половину текущего секретного числа. Для точных временных отсечек нужен корректный источник времени. Сверяй режим и ориентацию при инверсии.

[Пример восстановления заряда](../assets/charge-overlay-tsu.lua) → Progress Bar → Custom → TSU → Event(s). События PLAYER_ENTERING_WORLD SPELL_UPDATE_CHARGES SPELL_UPDATE_COOLDOWN SPELLS_CHANGED PLAYER_SPECIALIZATION_CHANGED. Источник прогресса — первый триггер, автоматический диапазон. Задай первому дополнительному сегменту контрастный цвет. 108853 — Fire Blast для мага. Для переноса выбери известную способность с зарядами. Фактический максимум берётся из maxCharges. При восстановлении накладывается один сегмент шириной 1, elapsed по умолчанию. При завершении замени список на пустой. При отсутствии таймера остаются только заряды. Не переноси тестовый secretwrap и отладочную печать из оригинала.

На 71601 у currentCharges Scalar + Format с публичным ID. На 71569 нет гарантии Quantity, поэтому **не применяй эту полосу с закрытыми зарядами на 71569**. Используй обычный Cooldown с GetSpellChargeDuration или откажись от индикатора числа. На 71586 проверь поведение штатного AuraBar. Мок TSU не измеряет геометрию сегментов.

## Внешние защитные способности

Когда нужны название эффекта, имя кастера и оставшееся время, используй [нативный список](tooling.md#внешняя-защита). Его кнопками управляет Blizzard. При отсутствии имени пропадает только подпись источника.

[ExternalDefensives and Taunts](https://wago.io/dNTHCRdOy) Reloe проверяет addedAuras через IsAuraFilteredOutByInstanceID с HELPFUL|EXTERNAL_DEFENSIVE. В ветке полного обновления исходник сверяет существующие состояния, но может пропустить уже активный бафф. [Адаптация TSU](../assets/external-defensives-tsu.lua) → Dynamic Group с дочерним Progress Bar → Custom → TSU → Event(s), PLAYER_ENTERING_WORLD UNIT_AURA:player ADDON_RESTRICTION_STATE_CHANGED. Источник — первый триггер, текст %n. Один клон на открытый auraInstanceID. Отбор делает Blizzard. При каждом обновлении строится снимок только этой категории, включая старт. Для массовых рейдовых фреймов лучше инкрементальные added/updated/removed и полная сверка при isFullUpdate. Смена юнита требует очистки. Отсутствие данных при ограничениях не доказывает отсутствия защиты. Если нет доступа к списку или таймеру, используй нативную группу AuraContainer.

[ExternalDefensives](https://wago.io/6wQgOf1I3), [RG Raid CD](https://wago.io/XYgy6OJ8Y), [RG Important Debuffs](https://wago.io/uoObm3M85), [Aura Matrix](https://wago.io/BCXgfwdGd) и [12.1 examples](https://wago.io/u3mDSxLkt) показывают переиспользование кнопок, фильтры, границы диспела и нативное оформление. В initializeFrame сначала создай группу анимации, все анимации и дочерние цели, затем button:AddAuraShownAnimation(group). После привязки ограничены добавление анимаций и чтение прогресса. Для изменения существующей группы используй SetAuraGroupCandidateFilters с тем же ключом в разрешённом контексте. Не добавляй новую группу на каждый UNIT_AURA.

## Подземелья, рейд и координация

- [Yûkero S2](https://wago.io/DfWtfh5H_) содержит 107 Boss Mod Timer и 97 Boss Mod Announce. [Kieran S2](https://wago.io/ZwE61fKnC) содержит 224 и 142 соответственно. Это количество записей триггеров с повторами. Разделяй прогноз по таймеру, факт объявления и личную ауру. Для примера за 5 секунд выбери Boss Mod Timer → Remaining ≤ 5, для факта Boss Mod Announce. Требуется работающий источник событий BossMods.lua. Не предполагай, что каждый таймер Blizzard автоматически доступен через BigWigs или DBM.
- [Memory Game P3](https://wago.io/MXNrT_8cZ) сочетает Boss Mod Stage = 3 с поиском текста Memory Game. В исходнике заполнен ID, но use_spellId выключен. Проверяй флаги, локализацию и реальный ключ объявления. [Вариант полосы](https://wago.io/_mxzP-wRk) использует таймер и продление.
- [Lura Interrupts](https://wago.io/ymoJBMQF0) разбирает очереди из заметки, рассылает локальные ScanEvents и отменяет полосы. Отдельно держи план и подтверждение. Сбрасывай номер попытки и таймеры на ENCOUNTER_END. Не рассчитывай на читаемый чужой spellID или UNIT_DIED из журнала. [Beloren Soak](https://wago.io/9YuNhOn6X) и [список ключей](https://wago.io/AewmpxazM) используют межклиентские сообщения. ScanEvents работает только локально. Приём требует проверки отправителя, префикса, канала, формата и ограничений чата. Не исполняй входящие строки.
- [Private Aura Group](https://wago.io/v0LM0WbPK) использует AddPrivateAuraAnchor. Сохраняй возвращённый handle и удаляй через RemovePrivateAuraAnchor до повторной привязки и при выгрузке с учётом lockdown. Приватный якорь не открывает данные ауры. [HoTs с FrameSort](https://wago.io/JlRpDARJp) демонстрирует пересчёт порядка по событию, без гарантии доступа к конкретному баффу.
- [Ironfur Timeline](https://wago.io/vtXgl654f) моделирует отдельные сроки завершения по своим успешным кастам. В версии 1.0.0 автор предполагает базу 7/9 с, +3 с от Guardian of Elune и два дополнительных срабатывания после определённых CD. Эти константы не проверены для 12.2. После reload нет истории. Не выдавай за фактические стаки, броню или списание ярости. [Celestial Might](https://wago.io/0mR0ablqJ) распознаёт конкретную штатную подсветку через SPELL_ACTIVATION_OVERLAY_SHOW. Не сбрасывай состояние по чужому HIDE. ID текстуры и позиция зависят от сборки.

Офлайн проверены только собственные адаптации с загрузчиком m101/m103 и имитацией API. Для клиента проверь обычный каст и канал, оба флага независимо, смену цели, набор и завершение зарядов, два сейва одновременно и загрузку с активным баффом. Повтори в бою мира, М+ и рейда. Успех чужого импорта на другой сборке не подтверждает текущий результат.
