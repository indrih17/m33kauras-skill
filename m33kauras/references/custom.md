# Поля редактора и состояния

Сверяй [Custom Code Blocks](https://github.com/m33shoq/M33kAuras/wiki/Custom-Code-Blocks) и [TSU](https://github.com/m33shoq/M33kAuras/wiki/Trigger-State-Updater-%28TSU%29) с GenericTrigger.lua и TSUHelpers.lua нужной версии.

- Custom → Status → Event(s) для пересчитываемого предиката. Поле Trigger принимает функцию function(event, ...) ... end. На STATUS перечитай состояние. False вызывает Untrigger, пустой у Status в m101 по умолчанию скрывает. Если задан явный Untrigger, он должен вернуть true для скрытия.
- Custom → Event для импульса с аргументами. Укажи Hide → Timed или Custom Untrigger. Не рассчитывай на STATUS для Event.
- Custom → Trigger State Updater → Event(s) для клонов, нескольких полей или собственного прогресса. function(allstates, event, ...) ... end. Оставь счётчик выключенным, иначе после allstates добавляется counter. Status и TSU обычно получают STATUS, это может меняться через information.forceEvents. OPTIONS даёт превью без таймеров, звуков и записи статистики.
- Список событий разделяется пробелами или запятыми. UNIT_AURA:player:target регистрирует юнитов, UNIT_POWER_FREQUENT:player:RAGE ошибочно считает RAGE вторым юнитом. Фильтруй payload в функции. Не включай Every Frame для событийного кода. TRIGGER:1 передаёт event, номер и таблицу состояний по cloneId. Не меняй чужие состояния, не создавай циклов. M33kAuras.ScanEvents("MY_UNIQUE_EVENT", ...) ставит событие в очередь.
- В Actions → On Init, On Load, On Unload, On Show, On Hide вставляй тело без function. Init задаёт общие функции и кэш в aura_env до появления клонов. Load/Unload обслуживают подписки всей ВА, Show/Hide относятся к видимости. Отменяй тикеры и очищай кэш даже при выгрузке без показа. Учитывай повторное открытие опций. aura_env.config содержит настройки, aura_env.state доступно в контексте региона, aura_env.saved используй только для разрешённых сохраняемых данных.
- В sandbox WeakAuras и M33kAuras указывают на фасад, _G тоже проходит через sandbox. pcall, xpcall, loadstring, getfenv, setfenv, RunScript и ряд действий заблокированы. Не опирайся на Private и не меняй методы общих объектов.

## TSU

Ключ "" для одного состояния, для клонов стабильный открытый ID. В allstates храни только обычные таблицы состояний. Закрытое поле в поддерживаемом отображении допустимо. show, changed, ключи и решения должны быть открытыми.

- allstates:Update(key, fields) создаёт или рекурсивно дополняет запись, nil не удаляет старое поле. Replace заменяет набор полей, Remove и RemoveAll помечают скрытие. Get(key, field) читает. В m101 Update учитывает секретность скаляров, при Replace проверь путь удаления полей. Методы выставляют changed и признак изменения таблицы. После нескольких методов можно завершить без return, явное false подавляет обновление. При ручном изменении поставь state.changed=true и верни true. Для скрытия вручную выставь show=false и changed=true.
- Прогресс static использует value и total. Для timed нужны доступные duration и expirationTime в секундах по GetTime(), при необходимости autoHide=true. Для durationObject передай durationObject и одноимённый progressType. При смене режима очищай поля прошлого режима. В Display выбери источник прогресса нужного триггера. %p даёт текущий прогресс, %t общий, %n имя, %s стаки. Для собственного текста %c задай функцию и частоту обновления.
- Custom Variables принимает выражение таблицы без return, например { delta = "number", readable = "bool" }. Это описание для редактора. Значения заполняются самим TSU. Не подменяй неизвестное число нулём.
