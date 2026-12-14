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
        "status.requested": "Запрос сохранён",
        "status.telegram": "Запрос отправлен наставнику в Telegram",
        "status.manual": "Запрос ждёт пересылки командой",
        "status.forwarded": "Команда переслала запрос наставнику",
        "status.unavailable": "Запрос сохранён, уведомление не отправлено",
        "status.consent_revoked": "Наставник отозвал согласие. Встреча отменена",
        "status.confirmed": "Наставник подтвердил встречу",
        "status.declined": "Взрослый не смог — выбери другую пробу",
        "status.cancelled": "Ты отменил запрос",
        "status.completed": "Проба пройдена",
        "status.not_completed": "Проба не получилась",
        "status.repeat_invited": "Взрослый пригласил тебя снова!",
        "safety": "Проба проходит в организации или по видео, в дневное время. Расскажи родителям, куда идёшь. Не отправляй никому номер телефона и адрес.",
        "hours": "ч",
        "minutes": "мин",
        "adult_msg": (
            "«Сынама» помогает школьникам Уральска попробовать профессию.\n"
            "«{nickname}», {grade} класс, хочет пройти у вас пробу «{title}» ({duration}).\n"
            "Укажите время и место или откажитесь по личной ссылке.\n{link}"
        ),
        "team_msg": "Перешлите запрос наставнику ({adult_id}) вручную.\n\n{message}",
        "adult_cancel_msg": "«Сынама» · Школьник{nickname} отменил запрос на пробу «{title}». Спасибо, что откликнулись!",
        "team_cancel_msg": "Сообщите наставнику ({adult_id}) об отмене.\n\n{message}",
        "open_request": "Ответить на запрос",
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
        "status.requested": "Сұраныс сақталды",
        "status.telegram": "Сұраныс тәлімгерге Telegram арқылы жіберілді",
        "status.manual": "«Сынама» тобы сұранысты тәлімгерге әлі жіберген жоқ",
        "status.forwarded": "«Сынама» тобы сұранысты тәлімгерге жіберді",
        "status.unavailable": "Сұраныс сақталды, хабарлама жіберілмеді",
        "status.consent_revoked": "Тәлімгер келісімін қайтарып алды. Кездесу өтпейді",
        "status.confirmed": "Тәлімгер кездесуді растады",
        "status.declined": "Ересек бос емес — басқа сынама таңда",
        "status.cancelled": "Сен сұранысты болдырмадың",
        "status.completed": "Сынама өтті",
        "status.not_completed": "Сынама болмады",
        "status.repeat_invited": "Ересек сені тағы шақырды!",
        "safety": "Сынама ұйымда немесе бейне арқылы, күндізгі уақытта өтеді. Қайда баратыныңды ата-анаңа айт. Ешкімге телефон нөміріңді және мекенжайыңды жіберме.",
        "hours": "сағ",
        "minutes": "мин",
        "adult_msg": (
            "«Сынама» Орал оқушыларына мамандықты байқап көруге көмектеседі.\n"
            "{grade}-сынып оқушысы «{nickname}» сізде «{title}» сынамасынан өткісі келеді ({duration}).\n"
            "Жеке сілтеме арқылы уақыт пен орынды көрсетіңіз немесе бас тартыңыз.\n{link}"
        ),
        "team_msg": "Сұранысты тәлімгерге ({adult_id}) қолмен жіберіңіз.\n\n{message}",
        "adult_cancel_msg": "«Сынама» · Оқушы{nickname} «{title}» сынамасынан бас тартты. Уақыт бөлгеніңізге рақмет!",
        "team_cancel_msg": "Тәлімгерге ({adult_id}) кездесудің өтпейтінін хабарлаңыз.\n\n{message}",
        "open_request": "Сұранысқа жауап беру",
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
