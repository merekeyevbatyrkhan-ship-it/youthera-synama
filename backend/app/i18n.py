"""Тексты интерфейса бэкенда на русском и казахском."""

LANGS = ("ru", "kk")

TEXTS = {
    "ru": {
        "interest.hands": "Сделать руками",
        "interest.tech": "Разобраться в технике",
        "interest.people": "Поговорить с людьми",
        "format.task": "Задача",
        "format.talk": "Разговор с наставником",
        "format.visit": "Визит с заданием",
        "district.center": "Центр",
        "district.north_east": "Северо-Восток",
        "district.depot": "Деповская",
        "district.zachagansk": "Зачаганск",
        "district.online": "Онлайн",
        "reason.interest_primary": "Совпадает с тем, что ты выбрал",
        "reason.interest_secondary": "Частично про твой интерес",
        "reason.short": "Короткая — легко начать",
        "reason.format": "Нужный тебе формат",
        "reason.lang": "Взрослый говорит на твоём языке",
        "reason.verified": "Взрослый реально подтвердил участие",
        "reason.skills": "Похоже на то, что тебе понравилось",
        "reason.new_adult": "Новый взрослый — новый взгляд",
        "reason.new_direction": "Другое направление — проверить себя",
        "status.requested": "Запрос отправлен, ждём ответа взрослого",
        "status.confirmed": "Взрослый подтвердил — можно идти на пробу",
        "status.declined": "Взрослый не смог — выбери другую пробу",
        "status.cancelled": "Ты отменил запрос",
        "status.completed": "Проба пройдена",
        "status.not_completed": "Проба не получилась",
        "status.repeat_invited": "Взрослый пригласил тебя снова!",
        "safety": "Проба проходит в организации или по видео, в дневное время. Расскажи родителям, куда идёшь. Не отправляй никому номер телефона и адрес.",
        "hours": "ч",
        "minutes": "мин",
        "adult_msg": (
            "Здравствуйте! Через «Сынама» школьник(-ца) «{nickname}», {grade} класс, "
            "хочет пройти у вас пробу: «{title}» (~{duration}).\n"
            "Подтвердить, предложить время или отказаться: {link}"
        ),
        "team_msg": "Нет Telegram у взрослого ({adult_id}). Перешлите вручную:\n\n{message}",
        "open_request": "Открыть запрос",
    },
    "kk": {
        "interest.hands": "Қолмен жасау",
        "interest.tech": "Техниканы түсіну",
        "interest.people": "Адамдармен сөйлесу",
        "format.task": "Тапсырма",
        "format.talk": "Тәлімгермен әңгіме",
        "format.visit": "Тапсырмасы бар сапар",
        "district.center": "Орталық",
        "district.north_east": "Солтүстік-Шығыс",
        "district.depot": "Деповская",
        "district.zachagansk": "Зачаганск",
        "district.online": "Онлайн",
        "reason.interest_primary": "Сен таңдағанмен сәйкес келеді",
        "reason.interest_secondary": "Қызығушылығыңа ішінара сай",
        "reason.short": "Қысқа — бастау оңай",
        "reason.format": "Саған керек формат",
        "reason.lang": "Ересек сенің тіліңде сөйлейді",
        "reason.verified": "Ересек қатысуын шын растады",
        "reason.skills": "Саған ұнағанға ұқсас",
        "reason.new_adult": "Жаңа ересек — жаңа көзқарас",
        "reason.new_direction": "Басқа бағыт — өзіңді сынап көр",
        "status.requested": "Сұраныс жіберілді, ересектің жауабын күтеміз",
        "status.confirmed": "Ересек растады — сынамаға баруға болады",
        "status.declined": "Ересек бос емес — басқа сынама таңда",
        "status.cancelled": "Сен сұранысты болдырмадың",
        "status.completed": "Сынама өтті",
        "status.not_completed": "Сынама болмады",
        "status.repeat_invited": "Ересек сені тағы шақырды!",
        "safety": "Сынама ұйымда немесе бейне арқылы, күндізгі уақытта өтеді. Қайда баратыныңды ата-анаңа айт. Ешкімге телефон нөміріңді және мекенжайыңды жіберме.",
        "hours": "сағ",
        "minutes": "мин",
        "adult_msg": (
            "Сәлеметсіз бе! «Сынама» арқылы {grade}-сынып оқушысы «{nickname}» "
            "сізде сынамадан өткісі келеді: «{title}» (~{duration}).\n"
            "Растау, уақыт ұсыну немесе бас тарту: {link}"
        ),
        "team_msg": "Ересекте Telegram жоқ ({adult_id}). Қолмен жіберіңіз:\n\n{message}",
        "open_request": "Сұранысты ашу",
    },
}


def norm_lang(lang: str | None) -> str:
    return lang if lang in LANGS else "ru"


def t(lang: str, key: str, **kwargs) -> str:
    text = TEXTS[norm_lang(lang)].get(key) or TEXTS["ru"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def duration_label(hours: float, lang: str) -> str:
    if hours < 1:
        return f"{round(hours * 60)} {t(lang, 'minutes')}"
    value = int(hours) if float(hours).is_integer() else hours
    return f"{value} {t(lang, 'hours')}"
