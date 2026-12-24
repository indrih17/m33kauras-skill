# M33kAuras m101 · совместимость с sandbox

> База 12.1.7. Для 12.2 сначала примени [матрицу 71601 и замены примеров](matrix-71601.md). Проверяй права результата и конкретного метода.

Проверено офлайн на 12.1.7.71586, KiraUI-Plugin 1.29, MainX_Weakauras (экспорт m101). Реальный загрузчик пользовательского кода — M33kAuras.LoadFunction из AuraEnvironment.lua. Private.LoadFunction создаёт другую среду и для такой проверки не годится. Код примеров написан отдельно, без зависимости от KiraUI, Mainx_Suite или их внутренних таблиц.

| Задача | Результат и граница |
|---|---|
| CreateFrame, C_XMLUtil, C_Spell, C_CurveUtil, Enum | M101 пропускает существующие глобальные API в custom-код. Отсутствие API в конкретном клиенте и отказ нативного метода по-прежнему возможны. |
| AuraContainer, AddAuraSlot, AddAuraGroup | Прошли создание через заглушку CreateFrame и настоящие методы приёма параметров Blizzard в тесте. Отдельно проверена логика допуска ID на враждебной и дружественной целях. Создание шаблона, секретная геометрия, работа в бою и кадры обновления требуют проверки WoW. |
| SetDurationText, SetDurationCooldown, AddPandemicRegion, SetAlpha | Вызовы дошли до тестовых объектов. Нативные ограничения сверены по исходникам, реальная привязка движком в тест не входит. |
| pcall, xpcall | Проверено, что обращения вызывают SandboxForbidden и дают функцию-заглушку. Проверка type(pcall) не поможет. В частности, pcall(CreateFrame, ...) не вызовет CreateFrame. |
| _G, WeakAuras, M33kAuras, C_Timer | _G тоже фильтруется. Оба имени аддона ведут к фасаду. NewTicker, NewTimer, After обёрнуты. Не рассчитывай на автоматическую отмену. В других callback сохраняй локальную ссылку на нужные данные. |
| Код обычного аддона | Не копируй ns, SavedVariables, регистрацию slash-команд, смену CVar или правки чужих защищённых фреймов. Если ошибка создания виджета требует перехвата или отдельной инфраструктуры, сообщи границу и предложи отдельный модуль. |

## Поля редактора для трёх примеров

Выбери один файл на отдельную ВА. Регион Empty, без клонов, независимый якорь на экран. Для цели 36×36, покрытия 88×30, полоски CD 96×6. Load по нужному классу и специализации. Содержимое файла целиком → Actions → On Init, без внешнего function. Включи поля действий.

- [Один DoT и окно обновления](../assets/target-dot-init.lua) и [покрытие шести целей](../assets/coverage-init.lua) описаны в [KiraUI](kira.md).
- [Последние пять секунд CD](../assets/cooldown-alpha-init.lua) описаны в [MainX](mainx.md).

Actions → On Show:

~~~lua
if aura_env.start then aura_env.start() end
~~~

Actions → On Hide и отдельно Actions → On Unload:

~~~lua
if aura_env.stop then aura_env.stop() end
~~~

Для одной цели используй Custom → Status → Event(s), события PLAYER_TARGET_CHANGED PLAYER_ENTERING_WORLD UNIT_FLAGS:target. Без Untrigger. Это видимость пустого родителя для враждебной цели. Показ иконки решает нативный слот. Не используй On Show этого родителя для сигнала о наложении.

~~~lua
function(event)
    if event == "OPTIONS" then return false end
    local ok = UnitCanAttack("player", "target")
    if issecretvalue(ok) or not ok then return false end
    if aura_env.refresh then aura_env.refresh() end
    return true
end
~~~

Для покрытия включи Load → In Combat, Custom → Status → Event(s). Строка событий NAME_PLATE_UNIT_ADDED NAME_PLATE_UNIT_REMOVED PLAYER_ENTERING_WORLD. Для CD используй штатный Cooldown Progress (Spell) → Barkskin 22812 → Show on Cooldown с исключением GCD. В файле поменяй ID вместе с триггером при адаптации. Для покрытия триггер:

~~~lua
function(event)
    if event == "OPTIONS" then return false end
    if aura_env.refresh then aura_env.refresh() end
    return true
end
~~~

Скрытие, выгрузка и повторный показ вызывают один и тот же идемпотентный код. Для массовых добавлений неймплейтов объединяй обновления в следующий кадр. Не вызывай start на каждом событии. Сначала проверь отсутствие ошибок вне боя. Если шаблон отсутствует, пример оставляет пустой регион. Не подменяй это сообщением «DoT отсутствует».

## Регрессия

Для регрессии на моках использовались lupa.lua51, tests/wow_stubs.lua из репозитория форка, AuraEnvironment.lua и AuraEnvironmentWrappedSystems.lua из аддона и Blizzard_AuraContainer из выгрузки интерфейса WoW. Проверь три визуальных шаблона, выбор цены и адаптированный TSU Железного меха, отказ при недоступном шаблоне, повторный показ, выбор целей, отмену тикера, закрытую альфу и блокировку pcall/xpcall. Учитывай подмену API кадров, securecopy, перечислений, валидатора строки фильтра и таймеров. Проверка не моделирует taint, secure delegates, реальные ограничения сервера или отрисовку.

В игре проверь повторное открытие /wa, смену цели с DoT на цель без него и обратно, обновление таймера, исчезновение последнего неймплейта, повторное появление, смерть, начало ключа, энкаунтер и снятие боя. Следи за Lua errors, SandboxForbidden, ADDON_ACTION_BLOCKED, оставшимися метками, дублирующимися таймерами. Не считай успешный тест на манекене подтверждением М+ и рейда.
