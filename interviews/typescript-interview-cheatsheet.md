# Конспект для собеседования: TypeScript (15 главных подводных камней и правил)

> Конспект сфокусирован на практических сценариях, ошибках компиляции и самых частых вопросах с фронтенд-собеседований. В каждом примере разобрано, почему TypeScript разрешает или блокирует код.

---

### 1. Excess Property Checks (Проверка на лишние свойства в свежих литералах)
**Вопрос:** Почему TypeScript ругается на лишнее свойство при прямой передаче объекта `{ ... }`, но пропускает тот же объект через переменную?  
**Ответ:** В TS работает структурная типизация (если структура совпадает по обязательным полям, тип подходит). Но для **свежих литералов объектов** компилятор включает строгую защиту от опечаток и запрещает любые неизвестные свойства.

```typescript
interface Point {
  x: number;
  y: number;
}

function printPoint(p: Point) {
  console.log(p.x, p.y);
}

const saved = { x: 10, y: 20, label: "Start" };
printPoint(saved); // ✅ Работает: обычная структурная проверка, лишнее поле игнорируется

// ❌ Ошибка: Object literal may only specify known properties, and 'label' does not exist in type 'Point'
// Свежий литерал проверяется строго, чтобы защитить от опечаток в опциональных полях
printPoint({ x: 10, y: 20, label: "Start" });
```

---

### 2. Опциональное свойство `prop?: T` против `prop: T | undefined`
**Вопрос:** В чём разница между `email?: string` и `email: string | undefined`?  
**Ответ:** Знак `?` разрешает **вообще не указывать ключ** в объекте. Запись `string | undefined` требует, чтобы ключ **обязательно присутствовал**, даже если его значение `undefined`.

```typescript
interface UserOptional {
  name: string;
  email?: string;
}

interface UserExplicit {
  name: string;
  email: string | undefined;
}

const u1: UserOptional = { name: "Анна" }; // ✅ Ключ email можно опустить
const u2: UserOptional = { name: "Анна", email: undefined }; // ✅ Тоже можно (если не включен exactOptionalPropertyTypes)

// ❌ Ошибка: Property 'email' is missing in type '{ name: string; }'
const u3: UserExplicit = { name: "Иван" };
const u4: UserExplicit = { name: "Иван", email: undefined }; // ✅ Ключ указан явно
```

---

### 3. `any` против `unknown`
**Вопрос:** Чем `unknown` отличается от `any` и почему `unknown` считается безопасным?  
**Ответ:** `any` полностью отключает проверку типов (разрешает делать с переменной что угодно). `unknown` — это типобезопасный аналог: положить туда можно любое значение, но перед использованием TS заставит проверить тип (сделать narrowing).

```typescript
let valAny: any = "hello";
valAny.toFixed(2); // ✅ TS молчит, но в рантайме будет TypeError!

let valUnknown: unknown = "hello";
// ❌ Ошибка: 'valUnknown' is of type 'unknown'. Нельзя вызывать методы без проверки
// valUnknown.toUpperCase();

if (typeof valUnknown === "string") {
  console.log(valUnknown.toUpperCase()); // ✅ После проверки TS сузил тип до string
}
```

---

### 4. `interface` против `type`
**Вопрос:** В чём принципиальная разница между `interface` и `type`?  
**Ответ:** `interface` описывает только объекты/классы и поддерживает **декларативное слияние (Declaration Merging)** — два интерфейса с одинаковым именем объединяются. `type` (псевдоним типа) умеет описывать примитивы, объединения (`|`), кортежи (`[string, number]`), но не объединяется повторным объявлением.

```typescript
interface Box {
  width: number;
}
interface Box {
  height: number; // ✅ Интерфейсы объединились в { width: number; height: number }
}
const b: Box = { width: 10, height: 20 };

type ID = string | number; // ✅ type может быть union-типом (interface так не умеет)

// ❌ Ошибка: Duplicate identifier 'ID' — type нельзя объявить повторно
// type ID = boolean;
```

---

### 5. `never` и исчерпывающая проверка (Exhaustiveness Checking)
**Вопрос:** Зачем нужен тип `never` в реальной разработке?  
**Ответ:** Тип `never` означает «значение, которого никогда не может быть». Его главный практический кейс — проверка в `switch/case`, что мы обработали все варианты union-типа. Если добавить новый вариант в union и забыть обработать его, код не скомпилируется.

```typescript
type Status = "loading" | "success" | "error";

function handleStatus(status: Status): string {
  switch (status) {
    case "loading":
      return "Загрузка...";
    case "success":
      return "Готово!";
    // Представим, что мы забыли case "error":
    default:
      // ❌ Ошибка: Type 'string' (значение "error") is not assignable to type 'never'
      // TS поймает необработанный случай ещё на этапе компиляции!
      const _exhaustiveCheck: never = status;
      return _exhaustiveCheck;
  }
}
```

---

### 6. Type Assertions (`as`) и Non-null Assertion (`!`)
**Вопрос:** В чём опасность оператора `as` и постфиксного `!`?  
**Ответ:** Они не преобразуют данные в рантайме, а просто заставляют компилятор «поверить на слово» разработчику и отключить проверку. Если в рантайме придёт другое значение, приложение упадёт.

```typescript
const input = document.getElementById("missing-id"); // тип: HTMLElement | null

// Оператор ! говорит TS: "Я гарантирую, что здесь не null и не undefined"
// ❌ Опасность: скомпилируется, но в рантайме выбросит TypeError: Cannot read properties of null
console.log(input!.innerHTML);

// Приведение через as обманывает компилятор
const num = ("не число" as unknown) as number;
// ❌ Скомпилируется без ошибок, но в рантайме вернёт "NaN" или упадёт при специфичных методах
console.log(num.toFixed(2));
```

---

### 7. `as const` (Const Assertions)
**Вопрос:** Что делает `as const` на конце объекта или массива?  
**Ответ:** Делает все свойства глубоко `readonly`, а типы значений сужает до конкретных литералов (не `string`, а конкретно `"GET"`), превращая массив в кортеж фиксированной длины.

```typescript
const configNormal = {
  method: "GET", // тип: string (можно перезаписать на любую строку)
  retries: 3,    // тип: number
};

const configConst = {
  method: "GET", // тип: readonly "GET"
  retries: 3,    // тип: readonly 3
} as const;

// ❌ Ошибка: Cannot assign to 'method' because it is a read-only property
// configConst.method = "POST";

function sendRequest(method: "GET" | "POST") {}
sendRequest(configConst.method); // ✅ Работает, т.к. тип строго "GET"
// sendRequest(configNormal.method); // ❌ Ошибка: string не подходит для "GET" | "POST"
```

---

### 8. Type Guards (Сужение типов) и предикаты `is`
**Вопрос:** Как научить TypeScript понимать кастомные функции проверки типов?  
**Ответ:** Обычная функция, возвращающая `boolean`, не сужает тип снаружи. Чтобы TS понял, что после `if (isFish(pet))` переменная имеет конкретный тип, используют предикат `pet is Fish`.

```typescript
interface Fish { swim: () => void; }
interface Bird { fly: () => void; }

// Если написать `: boolean`, внутри if всё равно будет ошибка
function isFish(pet: Fish | Bird): pet is Fish {
  return (pet as Fish).swim !== undefined;
}

function move(pet: Fish | Bird) {
  if (isFish(pet)) {
    pet.swim(); // ✅ TS точно знает, что это Fish
  } else {
    pet.fly();  // ✅ TS методом исключения понял, что это Bird
  }
}
```

---

### 9. Базовые Utility Types (`Partial`, `Required`, `Pick`, `Omit`, `Record`)
**Вопрос:** Как быстро трансформировать существующие интерфейсы без дублирования кода?  
**Ответ:** Использовать встроенные утилитарные типы.

```typescript
interface Todo {
  id: number;
  title: string;
  description: string;
  completed: boolean;
}

// 1. Partial<T> — все поля становятся необязательными (удобно для PATCH-запросов)
type TodoUpdate = Partial<Todo>;

// 2. Pick<T, Keys> — взять только указанные поля
type TodoPreview = Pick<Todo, "id" | "title">;

// 3. Omit<T, Keys> — взять всё, кроме указанных полей (удобно для создания новой сущности без id)
type TodoCreate = Omit<Todo, "id">;

// 4. Record<K, V> — словарь с ключами типа K и значениями типа V
const todoMap: Record<number, TodoPreview> = {
  1: { id: 1, title: "Выучить TS" },
};
```

---

### 10. Дженерики (Generics) и ограничения `extends`
**Вопрос:** Зачем нужны дженерики и как ограничить передаваемый в них тип?  
**Ответ:** Дженерик `<T>` — это переменная для типа, которая сохраняет связь между входными и выходными данными. Ключевое слово `extends` задаёт минимальные требования к `T`.

```typescript
// Без extends TS не знает, есть ли у T свойство .length
function getLength<T extends { length: number }>(item: T): number {
  return item.length; // ✅ Гарантировано, что .length существует
}

getLength("Привет");     // ✅ string имеет .length
getLength([1, 2, 3]);    // ✅ массив имеет .length
// ❌ Ошибка: Argument of type 'number' is not assignable to parameter of type '{ length: number; }'
// getLength(123);
```

---

### 11. Оператор `keyof` и `typeof` на уровне типов
**Вопрос:** Как безопасно получить тип ключей объекта или вывести тип из готовой JS-переменной?  
**Ответ:** `typeof` в контексте типов берёт структуру JS-объекта, а `keyof` собирает все его ключи в union-тип.

```typescript
const user = {
  id: 1,
  name: "Алексей",
  isAdmin: false,
};

// Выводим тип прямо из переменной
type UserType = typeof user; // { id: number; name: string; isAdmin: boolean }
type UserKeys = keyof UserType; // "id" | "name" | "isAdmin"

function getProp<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}

const userName = getProp(user, "name"); // ✅ Тип автоматически выведен как string
// ❌ Ошибка: Argument of type '"age"' is not assignable to parameter of type '"id" | "name" | "isAdmin"'
// getProp(user, "age");
```

---

### 12. Ковариантность и Контравариантность (почему функции ведут себя «наоборот»)
**Вопрос:** Почему массив собак можно передать туда, где ждут массив животных, а функцию обработки собак — нельзя передать туда, где ждут обработчик любых животных?  
**Ответ:** При включённом `strictFunctionTypes` параметры функций **контравариантны** (сужаются в обратную сторону). Если функция готова принять любое животное, она справится с собакой. Но если функция умеет работать *только* с собаками (`bark()`), а ей подсунут кошку, код упадёт.

```typescript
interface Animal { name: string; }
interface Dog extends Animal { bark: () => void; }

let handleAnimal = (a: Animal) => console.log(a.name);
let handleDog = (d: Dog) => d.bark();

// ✅ Можно: функция, умеющая работать с любым Animal, легко обработает Dog
handleDog = handleAnimal;

// ❌ Ошибка: Type '(d: Dog) => void' is not assignable to type '(a: Animal) => void'
// Если присвоить, то вызов handleAnimal({ name: "Мурзик" }) попытается вызвать .bark() у кота!
// handleAnimal = handleDog;
```

---

### 13. `Object.keys()` возвращает `string[]`, а не `(keyof T)[]`
**Вопрос:** Почему при переборе ключей объекта через `Object.keys(obj)` TypeScript ругается на обращение `obj[key]`?  
**Ответ:** Из-за структурной типизации (см. пункт 1) в объекте в рантайме могут оказаться лишние поля, о которых интерфейс не знает. Поэтому TS намеренно типизирует `Object.keys()` как `string[]`.

```typescript
interface Person {
  name: string;
  age: number;
}

const person: Person = { name: "Олег", age: 30 };

Object.keys(person).forEach((key) => {
  // ❌ Ошибка: Element implicitly has an 'any' type because expression of type 'string' can't be used to index type 'Person'
  // console.log(person[key]);

  // ✅ Решение: явно привести ключ к keyof Person (если уверены, что лишних ключей нет)
  console.log(person[key as keyof Person]);
});
```

---

### 14. Разница между `void` и `undefined` в возвращаемом типе функций
**Вопрос:** Почему функция, возвращающая число, без проблем передаётся в коллбэк с типом `() => void`?  
**Ответ:** `() => void` означает «вызывающий код **игнорирует** возвращаемое значение», а не «функция обязана ничего не возвращать». Это сделано для совместимости с методами вроде `Array.prototype.forEach`.

```typescript
type VoidFn = () => void;

// ✅ Работает! Возвращаемая строка просто игнорируется вызывающей стороной
const fn1: VoidFn = () => {
  return "какой-то результат";
};

// Пример из жизни: array.push() возвращает новую длину массива (number), но в forEach это валидно
const dst: number[] = [];
[1, 2, 3].forEach((el) => dst.push(el)); // ✅ Ошибки нет, хотя коллбэк возвращает number
```

---

### 15. Дискриминируемые объединения (Discriminated Unions)
**Вопрос:** Как правильно типизировать состояния запроса (загрузка / успех / ошибка), чтобы не плодить кучу опциональных полей `data?: ...; error?: ...`?  
**Ответ:** Использовать общее литеральное поле-тег (дискриминант), например `status`. После проверки `status` TypeScript сам откроет доступ только к нужным полям.

```typescript
type RequestState =
  | { status: "loading" }
  | { status: "success"; data: string[] }
  | { status: "error"; error: Error };

function renderState(state: RequestState) {
  // ❌ Ошибка: Property 'data' does not exist on type 'RequestState' (пока статус не проверен)
  // console.log(state.data);

  if (state.status === "success") {
    console.log(state.data.join(", ")); // ✅ TS точно знает, что здесь есть data и нет error
  } else if (state.status === "error") {
    console.error(state.error.message); // ✅ А здесь есть error
  }
}
```
