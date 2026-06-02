# Задание №3 — Секретный чат на Python (PlutoSDR)

Основа: [pluto-chat](https://github.com/ounguder/pluto-chat) + модуль шифрования и сниффер. 

| Пункт | Файл | Баллы |
|-------|------|-------|
| 3.1 Открытый чат | `pluto_chat_open.py` | 10 |
| 3.2 Шифрование | `pluto_chat_secure.py` + `crypto/` | до 30 |
| 3.3 Перехват | `intercept_decrypt.py` | +10 за команду |

## Установка (macOS / Linux)

```bash
cd ~/Documents/sdr_club/third_task
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**PlutoSDR на Mac:**

```bash
brew install libiio    # обязательно для USB
pip install -r requirements.txt
python check_pluto.py  # диагностика
```

Подключите Pluto по **USB**. Если `192.168.2.1` не пингуется — используйте **`--uri usb:`** (часто так на Mac).

```bash
python pluto_loopback_demo.py --uri usb: --key test --message "Привет"
```

Проверка без эфира (только криптография):

```bash
python tests/test_crypto.py
```

## Один ноутбук и один Pluto — можно ли?

| Задача | Один Pluto | Комментарий |
|--------|------------|-------------|
| 3.1 Два хоста по **эфиру** | ❌ полноценно | Нужны **2 Pluto** (TX 1000 / RX 900 на каждом, навстречу). Один USB нельзя открыть двумя программами сразу. |
| 3.1–3.2 Отработка дома | ✅ | Режим **digital loopback** — TX→RX внутри чипа, один процесс: |
| 3.3 Перехват чужой команды | ❌ | Нужен **второй** приёмник (второй Pluto или вы в эфире рядом с ними). |

**Демо на одном Pluto:**

```bash
source .venv/bin/activate
python pluto_loopback_demo.py --ip 192.168.2.1 --key test --message "Hello"
```

На защите честно скажите: loopback — проверка у себя; боевой чат — два Pluto на стенде.

**Альтернатива без второго Pluto:** попросите соседнюю команду быть «вторым хостом» — вы шлёте в эфир, они принимают (и наоборот).

---

## Схема на стенде (два хоста)

```
  Ноутбук A (Pluto A)                    Ноутбук B (Pluto B)
  TX 1000 MHz  ──эфир──►  RX 900 MHz     RX 900 MHz ◄── TX 1000 MHz
  RX 900 MHz   ◄──эфир──  TX 1000 MHz     TX 1000 MHz ──► RX 900 MHz
```

На **каждом** Pluto: TX LO = 1000 MHz, RX LO = 900 MHz (как в `pluto_chat_wo_setting.py`).

### 3.1 — открытый канал (10 баллов)

Терминал на **обоих** ноутбуках:

```bash
python pluto_chat_open.py --ip 192.168.2.1 --user teamA
# на втором:
python pluto_chat_open.py --ip 192.168.2.1 --user teamB
```

Напишите сообщение — на втором терминале должно появиться `user: ...`.

### 3.2 — шифрованный чат (30 баллов, AES-128)

**Одинаковые** `--cipher` и `--key` на обеих сторонах:

```bash
export PLUTO_KEY="radiobitva2026"
python pluto_chat_secure.py --ip 192.168.2.1 --cipher aes128 --key "$PLUTO_KEY"
```

В эфире передаётся только строка вида `AES1:...` — без ключа прочитать нельзя.

Цезарь (проще, меньше баллов):

```bash
python pluto_chat_secure.py --cipher caesar --key 7
```

### 3.3 — взлом чужой команды (+10)

Если противник использует **тот же** cipher и вы узнали ключ:

```bash
mkdir -p logs
python intercept_decrypt.py --ip 192.168.2.1 --cipher aes128 --key radiobitva2026
```

Лог: `logs/intercept.log`. На защите покажите строку `*** ВЗЛОМ: ...`.

## Переменные окружения

| Переменная | Пример |
|------------|--------|
| `PLUTO_IP` | `192.168.2.1` |
| `PLUTO_KEY` | общий секрет |
| `PLUTO_CIPHER` | `aes128` |
| `PLUTO_TX_LO_MHZ` | `1000` |
| `PLUTO_RX_LO_MHZ` | `900` |

## Отчёт

Шаблон: `report/REPORT.md` — скрины чата, лога перехвата, описание AES-128.

## Структура

```
third_task/
  pluto-chat-upstream/   # клон upstream
  crypto/                # AES-128, Цезарь
  pluto_chat_open.py
  pluto_chat_secure.py
  intercept_decrypt.py
  tests/test_crypto.py
```

## Оригинальный upstream

Меню-версия: `cd pluto-chat-upstream && python pluto_chat.py`
