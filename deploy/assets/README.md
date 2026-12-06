# Исходники фото товаров

- `labels/ibc/` — этикетки для кубов IBC 1000 кг (шаблон Raicon, PASHA 50/60, наклейка UN 2014).
- `labels/drum120/` — этикетки для бочек 120 кг (шаблон Raicon, Net 120 kg).
- `renders/ibc/` — рендеры кубов: `<товар>.png` (угол) и `<товар>-front.png` (спереди).
- `renders/drum120/` — рендеры бочек 120 кг.
- `labels/dye/`, `renders/dye/` — этикетки и фото коробок красителей 25 кг.
- `labels/original/`, `renders/original/` — оригинальные этикетки и фото: CAUSTIC SODA, SPANDEX CREORA.
- `labels/bags/`, `renders/bags/` — печать и фото мешков (POWERCON P CONZ: Корея и Китай).
- `blender/` — скрипты Blender: `blender_ibc2.py` (куб), `containers.py` (бочка, канистра, мешок, коробка), `labels.py` (этикетки).

В каталоге бота используются сжатые копии (webp) из `backend/app/catalog/chem/`.

## Скачать всё в папку ALL STUFF (Windows)
Откройте папку ALL STUFF, в адресной строке наберите `powershell` и Enter, затем вставьте команду из `deploy/assets/to-all-stuff.ps1` (первая строка).
