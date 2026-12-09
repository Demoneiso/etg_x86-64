# exteraGram x86_64

Порт оригинального **exteraGram** для Android x86_64 (в том числе Aluminium OS).

Это не ExteraLess: сборка использует upstream `exteraSquad/exteraGram`, включая оригинальный интерфейс и Python Plugin Engine.

## Текущий этап

- [x] Разрешить flavor `fullX64` в upstream Gradle-конфигурации.
- [x] Переключить Debug на стандартную debug-подпись (release keystore не требуется).
- [x] Добавить GitHub Actions для Debug-сборки.
- [ ] Проверить результат CI и запуск на Android x86_64.
- [ ] Проверить установку, импорт и выполнение Python-плагинов.
- [ ] Подготовить Release после успешных тестов.

## Сборка

GitHub Actions запускает workflow **Build exteraGram x86_64 (Debug)** при push в `main` или вручную через Actions.

Сборка выполняет:
1. Клонирование оригинального exteraGram с submodules.
2. Минимальный патч, который включает `fullX64`.
3. Сборку `:TMessagesProj:assembleFullX64Debug`.
4. Публикацию APK как Actions artifact.

## Важные ограничения

- Для первого этапа используется тестовый Telegram API ID/HASH. Для полноценного входа в аккаунт нужно будет добавить собственные ключи через GitHub Secrets и подключить их к workflow.
- Upstream Plugin Analyzer пока не поставляет x86_64-бинарник. Его статический анализ не включается в x86_64 APK; сам Python Plugin Engine и SDK остаются в flavor `full`. Работоспособность плагинов нужно подтвердить тестами на устройстве.
- Release не собирается до проверки Debug и плагинной системы.

Исходный проект: https://github.com/exteraSquad/exteraGram
