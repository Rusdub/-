# 3D-модель робота

Процедурная low-poly модель робота на [three.js](https://threejs.org).

![preview](preview.png)

| Файл | Что это |
|---|---|
| `src/robot.js` | Модель: функция `createRobot()` возвращает `THREE.Group` (ноги, торс, руки, голова — отдельные узлы) |
| `index.html` | Интерактивный просмотрщик: вращение, масштаб, анимация, кнопка «Скачать .glb» |
| `robot.glb` | Готовая модель в формате glTF Binary — открывается в Blender, Unity, Unreal, Godot, онлайн-вьюерах |
| `scripts/export-glb.mjs` | Пересобирает `robot.glb` и `preview.png` через headless Chromium |

## Запуск

```bash
npx serve .          # или python3 -m http.server
# открыть http://localhost:3000
```

## Пересборка GLB

```bash
npm install
node scripts/export-glb.mjs   # нужен playwright (локально или глобально)
```
