# Конспект для собеседования: JavaScript (15 каверзных вопросов и тонкостей)

> Даже при хорошем знании JS на собеседованиях проверяют знание спецификации и «подводных камней»: работу Event Loop, потери контекста `this`, приведение типов и особенности встроенных структур.

---

### 1. Event Loop: порядок выполнения синхронного кода, Microtasks и Macrotasks
**Вопрос:** В каком порядке выведутся числа в консоль и почему?  
**Ответ:** Сначала выполняется весь синхронный стек вызовов (`1`, `5`). Затем Event Loop опустошает **всю очередь микрозадач** (`Promise.then`, `queueMicrotask` -> `3`, `4`). И только потом берёт **одну** макрозадачу (`setTimeout`, `setInterval` -> `2`).

```javascript
console.log("1: Синхронный старт");

setTimeout(() => {
  console.log("2: Macrotask (setTimeout)");
}, 0);

Promise.resolve()
  .then(() => {
    console.log("3: Microtask 1");
  })
  .then(() => {
    console.log("4: Microtask 2 (выполнится ДО setTimeout!)");
  });

console.log("5: Синхронный финиш");

// Порядок вывода: 1 -> 5 -> 3 -> 4 -> 2
```

---

### 2. Потеря контекста `this` при передаче метода как коллбэка
**Вопрос:** Что выведет код и как починить потерю `this`?  
**Ответ:** При передаче `user.sayHi` в `setTimeout` мы передаём только ссылку на функцию без самого объекта `user`. При вызове в строгом режиме (`"use strict"`, который по умолчанию в ES-модулях) `this` станет `undefined` (в нестрогом — `window`).

```javascript
"use strict";

const user = {
  name: "Максим",
  sayHi() {
    console.log(`Привет, ${this.name}`);
  },
};

// ❌ Ошибка в рантайме: Cannot read properties of undefined (reading 'name')
// setTimeout(user.sayHi, 100);

// ✅ Решение 1: обернуть в стрелочную функцию
setTimeout(() => user.sayHi(), 100);

// ✅ Решение 2: жёстко привязать контекст через .bind()
setTimeout(user.sayHi.bind(user), 100);
```

---

### 3. Особенности стрелочных функций (4 главных отличия от `function`)
**Вопрос:** Чем стрелочная функция отличается от обычной `function declaration`?  
**Ответ:**
1. **Нет своего `this`** — берёт `this` из внешнего лексического окружения (и его нельзя поменять через `.call()`, `.apply()` или `.bind()`).
2. **Нельзя вызвать с `new`** — у стрелочных функций нет внутреннего метода `[[Construct]]` и свойства `prototype`.
3. **Нет псевдомассива `arguments`** — вместо него используют rest-параметры `(...args)`.
4. **Не всплывает (no hoisting)** до инициализации, если записана в `const/let`.

```javascript
const arrow = () => {
  // ❌ Ошибка: arrow is not a constructor
  // new arrow();
};

const obj = {
  name: "Тест",
  // ❌ Ловушка: стрелочная функция как метод объекта возьмёт this из глобальной области, а не obj!
  badMethod: () => console.log(this.name),
};
```

---

### 4. Замыкания (Closures) и классическая ловушка `var` в цикле `for`
**Вопрос:** Почему цикл с `var` выведет `3, 3, 3`, а с `let` — `0, 1, 2`?  
**Ответ:** У `var` функциональная/глобальная область видимости — на все итерации создаётся **одна общая переменная `i`**, которая к моменту срабатывания таймеров уже равна `3`. Для `let` на каждой итерации цикла создаётся **новое лексическое окружение** со своей копией `i`.

```javascript
for (var i = 0; i < 3; i++) {
  setTimeout(() => console.log("var:", i), 10); // Выведет: 3, 3, 3
}

for (let j = 0; j < 3; j++) {
  setTimeout(() => console.log("let:", j), 10); // Выведет: 0, 1, 2
}
```

---

### 5. Всплытие (Hoisting) и Temporal Dead Zone (TDZ)
**Вопрос:** Что произойдёт при обращении к `var`, `let` и `function` до их объявления в коде?  
**Ответ:**
* `function declaration` всплывает целиком — её можно вызывать до объявления.
* `var` всплывает и инициализируется значением `undefined`.
* `let` и `const` тоже всплывают в область видимости блока, но не инициализируются и находятся во **временной мёртвой зоне (TDZ)** — обращение к ним выбросит `ReferenceError`.

```javascript
console.log(sayHello()); // ✅ "Привет!" (function declaration всплыла целиком)
console.log(a);          // ✅ undefined (var всплыл без значения)

// ❌ Ошибка: ReferenceError: Cannot access 'b' before initialization (TDZ)
// console.log(b);

var a = 10;
let b = 20;
function sayHello() { return "Привет!"; }
```

---

### 6. Разница между `Promise.all`, `Promise.allSettled`, `Promise.race` и `Promise.any`
**Вопрос:** Какой комбинатор промисов выбрать для разных задач?  
**Ответ:**
* **`Promise.all([...])`** — ждёт выполнения всех. Если **хотя бы один** упадёт, сразу отклоняется с его ошибкой (остальные результаты теряются).
* **`Promise.allSettled([...])`** — ждёт завершения **всех** промисов независимо от успеха и возвращает массив объектов `{ status: "fulfilled" | "rejected", value | reason }`. Идеально для независимых запросов на дашборде.
* **`Promise.race([...])`** — возвращает результат **первого завершившегося** промиса (не важно, успех или ошибка). Удобно для реализации таймаута запроса.
* **`Promise.any([...])`** — ждёт **первого успешного** промиса (игнорирует ошибки, пока не упадут вообще все — тогда вернёт `AggregateError`).

```javascript
const p1 = Promise.reject("Ошибка сервера 1");
const p2 = Promise.resolve("Данные с сервера 2");

Promise.allSettled([p1, p2]).then(results => {
  // ✅ Получим оба статуса, приложение не упадёт из-за одного сломанного виджета
  console.log(results);
});
```

---

### 7. Неявное приведение типов (`==` против `===` и `Object.is`)
**Вопрос:** В чём разница между `===` и `Object.is()`, и почему `[] == ![]` даёт `true`?  
**Ответ:**
* `===` считает `NaN === NaN` ложью (`false`), а `+0 === -0` истиной (`true`). `Object.is()` исправляет оба этих случая (`Object.is(NaN, NaN) === true`, `Object.is(+0, -0) === false`).
* В `[] == ![]`: справа `![]` приводится к `false` (объект всегда truthy). Затем при нестрогом сравнении `==` обе стороны приводятся к числам: `Number([])` это `0`, и `Number(false)` тоже `0`. `0 == 0` $ightarrow$ `true`.

```javascript
console.log(NaN === NaN);        // false
console.log(Object.is(NaN, NaN)); // true
console.log(Object.is(+0, -0));   // false
```

---

### 8. Прототипное наследование и разница между `__proto__` и `prototype`
**Вопрос:** Где хранятся методы встроенных объектов и как работает цепочка прототипов?  
**Ответ:**
* `prototype` — это свойство **только функций-конструкторов и классов** (шаблон, который станет прототипом для будущих экземпляров, созданных через `new`).
* `[[Prototype]]` (доступен через `Object.getPrototypeOf(obj)` или устаревший `__proto__`) — это скрытая ссылка **любого объекта** на его родительский объект, в котором JS ищет свойство, если не нашёл в самом объекте.

```javascript
function Person(name) {
  this.name = name;
}
Person.prototype.greet = function () {
  return `Я ${this.name}`;
};

const p = new Person("Олег");
console.log(Object.getPrototypeOf(p) === Person.prototype); // ✅ true
console.log(p.hasOwnProperty("greet")); // ✅ false (метод лежит в прототипе, а не в самом p)
```

---

### 9. `Map` против обычного объекта `{}` и `Set` против массива `[]`
**Вопрос:** Зачем использовать `Map` и `Set`, если есть обычные объекты и массивы?  
**Ответ:**
* **`Map`**: ключами могут быть **любые типы** (объекты, функции, числа без приведения к строке), гарантируется порядок вставки, размер узнаётся за $O(1)$ через `.size`, нет коллизий со свойствами из `Object.prototype` (вроде `toString`).
* **`Set`**: хранит только уникальные значения (сравнение по алгоритму `SameValueZero`, где `NaN === NaN`), поиск `.has()` работает за $O(1)$ в отличие от `array.includes()` за $O(N)$.

```javascript
const map = new Map();
const keyObj = { id: 1 };
map.set(keyObj, "Секретные данные"); // ✅ Ключом стал сам объект, а не строка "[object Object]"
console.log(map.get(keyObj)); // "Секретные данные"

const unique = [...new Set([1, 2, 2, NaN, NaN])]; // ✅ [1, 2, NaN]
```

---

### 10. `WeakMap` и `WeakSet` — зачем они нужны?
**Вопрос:** Почему у `WeakMap` нет метода `.size` и его нельзя перебрать циклом?  
**Ответ:** Ключами в `WeakMap` могут быть только объекты, и ссылки на них **слабые (weak)**. Если на объект-ключ больше нет ссылок в остальном коде, сборщик мусора (Garbage Collector) удалит его из памяти автоматически, предотвращая утечки памяти. Так как момент очистки недетерминирован, размер `WeakMap` заранее неизвестен.

```javascript
let cache = new WeakMap();
let domNode = document.createElement("div");

cache.set(domNode, { clicks: 0 });
domNode = null; // ✅ Объект автоматически очистится сборщиком мусора вместе с записью в WeakMap
```

---

### 11. Поверхностное и глубокое копирование (`structuredClone`)
**Вопрос:** Почему `{ ...obj }` не спасает при копировании вложенных объектов и как правильно копировать в современном JS?  
**Ответ:** Spread-оператор `{ ...obj }` и `Object.assign()` делают только **поверхностную копию (shallow copy)** — вложенные объекты копируются по ссылке. В современном JS есть встроенный метод **`structuredClone()`**, который делает глубокую копию (включая `Date`, `Map`, `Set`, `ArrayBuffer` и даже циклические ссылки), но не умеет копировать функции и DOM-узлы.

```javascript
const original = { user: { name: "Аня" }, created: new Date() };

const shallow = { ...original };
shallow.user.name = "Катя";
console.log(original.user.name); // ❌ "Катя" — оригинал мутировал!

const deep = structuredClone(original);
deep.user.name = "Оля";
console.log(original.user.name); // ✅ "Катя" — оригинал не задет
```

---

### 12. Каррирование (Currying) и частичное применение
**Вопрос:** Как написать функцию `sum(a)(b)(c)` или универсальный каррировщик `curry(fn)`?  
**Ответ:** Каррирование — это трансформация функции от $N$ аргументов в цепочку функций от одного аргумента. Реализуется через замыкание и сравнение количества переданных аргументов с `fn.length` (количеством ожидаемых параметров функции).

```javascript
function curry(fn) {
  return function curried(...args) {
    // Если аргументов уже хватает — вызываем исходную функцию
    if (args.length >= fn.length) {
      return fn.apply(this, args);
    }
    // Иначе возвращаем функцию, которая дособерёт оставшиеся аргументы
    return function (...nextArgs) {
      return curried.apply(this, args.concat(nextArgs));
    };
  };
}

const add = (a, b, c) => a + b + c;
const curriedAdd = curry(add);
console.log(curriedAdd(1)(2)(3)); // ✅ 6
console.log(curriedAdd(1, 2)(3)); // ✅ 6
```

---

### 13. Генераторы (`function*`) и итераторы (`Symbol.iterator`)
**Вопрос:** Как сделать обычный объект перебираемым для цикла `for...of`?  
**Ответ:** Реализовать метод `[Symbol.iterator]`, который возвращает объект с методом `next()`, отдающим `{ value, done }`. Проще всего сделать это с помощью функции-генератора `*[Symbol.iterator]()`.

```javascript
const range = {
  from: 1,
  to: 3,
  *[Symbol.iterator]() {
    for (let current = this.from; current <= this.to; current++) {
      yield current;
    }
  },
};

console.log([...range]); // ✅ [1, 2, 3]
```

---

### 14. Всплытие и погружение событий (`event.target` vs `event.currentTarget`)
**Вопрос:** В чём разница между `event.target` и `event.currentTarget`, и как работает делегирование событий?  
**Ответ:**
* `event.target` — самый глубокий элемент, по которому **реально кликнули**.
* `event.currentTarget` — элемент, на котором **висит обработчик** (`addEventListener`).
* **Делегирование** — навешивание одного обработчика на общий родительский контейнер (например, `<ul>`) вместо 100 обработчиков на каждый `<li>`.

```javascript
document.querySelector("ul").addEventListener("click", (e) => {
  // e.currentTarget всегда <ul>
  // e.target может быть <span> внутри <li>, поэтому используем .closest()
  const li = e.target.closest("li");
  if (!li) return; // Кликнули мимо пункта списка
  console.log("Клик по пункту:", li.textContent);
});
```

---

### 15. `try / catch` и асинхронный код
**Вопрос:** Почему `try / catch` не поймает ошибку внутри `setTimeout` или не-awaited промиса?  
**Ответ:** `try / catch` работает синхронно в рамках текущего стека вызовов. Когда сработает `setTimeout`, блок `try / catch` уже давно завершится. Для промисов нужно использовать `await` внутри `async`-функции или метод `.catch()`.

```javascript
try {
  // ❌ Ошибка НЕ будет поймана этим try/catch!
  // setTimeout(() => { throw new Error("Бум!"); }, 100);
} catch (e) {
  console.log("Не сработает");
}

async function safeFetch() {
  try {
    // ✅ С await try/catch корректно поймает отклонение промиса
    const res = await fetch("/broken-url");
  } catch (err) {
    console.error("Поймали ошибку:", err);
  }
}
```
