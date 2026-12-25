# Конспект для собеседования: React 18 и React 19

> Конспект разделён на две части:
> 1. **React 18** — база, жизненный цикл хуков, производительность и конкурентный рендеринг (то, с чем работают в продакшене).
> 2. **React 19** — ключевые нововведения (Actions, новые хуки, отказ от `forwardRef`, React Compiler), чтобы уверенно ориентироваться на собеседовании даже без коммерческого опыта с 19-й версией.

---

# Часть 1. React 18 (База и продакшен-паттерны)

### 1. Правила хуков и почему их нельзя вызывать в `if` / циклах
**Вопрос:** Почему React запрещает вызывать хуки внутри условий или циклов?  
**Ответ:** Под капотом React хранит состояния всех хуков компонента в виде **односвязного списка** и при каждом ререндере сопоставляет их строго **по порядковому номеру вызова**. Если в одном из рендеров условие не сработает и один хук пропустится, все последующие хуки сдвинутся и прочитают чужие данные.

```jsx
function BrokenComponent({ isLoggedIn }) {
  // ❌ Ошибка: React Hook "useState" is called conditionally
  if (isLoggedIn) {
    const [user, setUser] = useState("Admin"); // Слот №1 при true, но при false слотом №1 станет theme!
  }
  const [theme, setTheme] = useState("dark");

  // ✅ Правильно: условие всегда пишется ВНУТРИ хука или после объявления всех хуков
  useEffect(() => {
    if (!isLoggedIn) return;
    console.log("Загружаем профиль");
  }, [isLoggedIn]);
}
```

---

### 2. Устаревшее замыкание (Stale Closure) в `useEffect` и таймерах
**Вопрос:** Почему счётчик внутри `setInterval` застревает на `1` и не растёт дальше?  
**Ответ:** При первом рендере эффект захватывает в замыкание начальное значение `count === 0`. Так как массив зависимостей `[]` пуст, эффект больше не перезапускается и при каждом тике таймера делает `setCount(0 + 1)`.

```jsx
function Counter() {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      // ❌ Баг: count здесь навсегда равен 0 из замыкания первого рендера!
      // setCount(count + 1);

      // ✅ Решение: функциональное обновление state (React сам передаст актуальное значение)
      setCount((prev) => prev + 1);
    }, 1000);

    return () => clearInterval(id);
  }, []);

  return <div>{count}</div>;
}
```

---

### 3. Автоматический батчинг (Automatic Batching) в React 18
**Вопрос:** Что изменилось в обновлении стейта в React 18 по сравнению с React 17?  
**Ответ:** В React 17 группировка (батчинг) нескольких вызовов `setState` в один ререндер работала только внутри синхронных обработчиков событий React. В асинхронном коде (`setTimeout`, `fetch`, промисы) каждый `setState` вызывал отдельный ререндер. В **React 18** батчинг работает **везде автоматически**.

```jsx
function handleFetch() {
  fetch("/api/data").then(() => {
    // В React 17 здесь было бы 2 отдельных ререндера.
    // В React 18 — всего 1 общий ререндер (Automatic Batching):
    setData(result);
    setLoading(false);
  });
}
```

---

### 4. Почему нельзя использовать индекс массива как `key` при изменении списка
**Вопрос:** Что сломается, если задать `key={index}` в списке, где элементы можно удалять или сортировать?  
**Ответ:** React использует `key` для сопоставления элементов виртуального DOM между рендерами. Если удалить первый элемент, второй элемент получит `index = 0`. React решит, что это *тот же самый* компонент, и перенесёт локальный стейт (например, текст в неконтролируемом `<input>`) от удалённого элемента к следующему.

```jsx
function TodoList({ items }) {
  return (
    <ul>
      {items.map((item, index) => (
        // ❌ Баг при удалении/перестановке: внутренний state инпута съедет на соседний элемент
        // <li key={index}><input defaultValue={item.text} /></li>

        // ✅ Правильно: стабильный уникальный ID из данных
        <li key={item.id}><input defaultValue={item.text} /></li>
      ))}
    </ul>
  );
}
```

---

### 5. `useMemo` и `useCallback` — когда они реально нужны, а когда вредят
**Вопрос:** Стоит ли оборачивать все функции в компоненте в `useCallback`?  
**Ответ:** Нет. Сами по себе `useMemo` и `useCallback` тратят память и время на сравнение зависимостей при каждом рендере. Они имеют смысл только в двух случаях:
1. Передача пропсов в дочерний компонент, обёрнутый в **`React.memo`** (иначе новая ссылка на функцию сломает мемоизацию ребёнка).
2. Использование функции или объекта в массиве зависимостей другого хука (`useEffect`).

```jsx
const ChildButton = React.memo(({ onClick }) => {
  console.log("Рендер кнопки");
  return <button onClick={onClick}>Нажми</button>;
});

function Parent() {
  const [count, setCount] = useState(0);

  // ✅ Здесь useCallback нужен: без него ChildButton будет ререндериться при каждом изменении count
  const handleClick = useCallback(() => {
    console.log("Клик!");
  }, []);

  return (
    <>
      <button onClick={() => setCount(c => c + 1)}>Счёт: {count}</button>
      <ChildButton onClick={handleClick} />
    </>
  );
}
```

---

### 6. `useRef` против `useState`
**Вопрос:** В чём разница между хранением данных в `useRef` и в `useState`?  
**Ответ:** Изменение `useState` запускает ререндер компонента, а обновление происходит асинхронно (значение поменяется только на следующем рендере). Мутация `ref.current` происходит **синхронно** и **не вызывает ререндер**. `useRef` используют для доступа к DOM-узлам и хранения мутабельных значений между рендерами (ID таймеров, предыдущие значения, флаги).

```jsx
function StopWatch() {
  const [seconds, setSeconds] = useState(0);
  const timerIdRef = useRef(null); // Смена ID таймера не должна вызывать ререндер

  const start = () => {
    if (timerIdRef.current) return;
    timerIdRef.current = setInterval(() => setSeconds(s => s + 1), 1000);
  };

  const stop = () => {
    clearInterval(timerIdRef.current);
    timerIdRef.current = null;
  };
}
```

---

### 7. `useEffect` против `useLayoutEffect`
**Вопрос:** Когда нужно использовать `useLayoutEffect` вместо `useEffect`?  
**Ответ:**
* `useEffect` срабатывает **асинхронно после того**, как браузер отрисовал кадр на экране.
* `useLayoutEffect` срабатывает **синхронно после мутации DOM, но ДО отрисовки кадра** браузером. Он нужен, если нужно измерить размеры DOM-элемента (например, позицию тултипа) и сразу изменить его координаты, чтобы пользователь не увидел визуального «моргания».

```jsx
function Tooltip({ targetRef }) {
  const [top, setTop] = useState(0);

  // ✅ Если использовать обычный useEffect, тултип сначала мелькнёт в координате 0, а потом прыгнет вниз
  useLayoutEffect(() => {
    const rect = targetRef.current.getBoundingClientRect();
    setTop(rect.bottom + 8);
  }, [targetRef]);

  return <div style={{ position: "fixed", top }}>Подсказка</div>;
}
```

---

### 8. Конкурентные хуки React 18: `useTransition` и `useDeferredValue`
**Вопрос:** Как в React 18 не дать тяжёлому рендеру списка заблокировать ввод текста в инпут?  
**Ответ:** Разделить обновления на срочные (ввод текста) и несрочные (фильтрация 10 000 элементов). `useTransition` помечает `setState` как низкоприоритетный — React может прервать фоновый рендер списка, если пользователь нажал следующую клавишу.

```jsx
function SearchPage({ bigList }) {
  const [query, setQuery] = useState("");
  const [filtered, setFiltered] = useState(bigList);
  const [isPending, startTransition] = useTransition();

  const handleChange = (e) => {
    const value = e.target.value;
    setQuery(value); // 1. Срочное обновление: инпут реагирует мгновенно

    startTransition(() => {
      // 2. Несрочное обновление: не блокирует интерфейс при быстром наборе текста
      setFiltered(bigList.filter(item => item.includes(value)));
    });
  };

  return (
    <>
      <input value={query} onChange={handleChange} />
      {isPending ? <p>Обновление списка...</p> : <List items={filtered} />}
    </>
  );
}
```

---

### 9. Strict Mode и двойной вызов `useEffect` в React 18
**Вопрос:** Почему в режиме разработки (`npm run dev`) в React 18 `useEffect` срабатывает дважды при монтировании компонента?  
**Ответ:** В React 18 `<StrictMode>` искусственно монтирует компонент, сразу размонтирует его (вызывая cleanup-функцию) и монтирует снова. Это стресс-тест, который помогает поймать забытые отписки от событий, веб-сокетов или незакрытые таймеры. В продакшен-сборке эффект вызывается один раз.

```jsx
useEffect(() => {
  const controller = new AbortController();

  fetch("/api/users", { signal: controller.signal })
    .then(res => res.json())
    .then(setUsers)
    .catch(err => {
      if (err.name !== "AbortError") console.error(err);
    });

  // ✅ Cleanup-функция отменит первый запрос при двойном монтировании в StrictMode
  return () => controller.abort();
}, []);
```

---

### 10. Контролируемые и неконтролируемые компоненты
**Вопрос:** В чём разница и когда что выбирать?  
**Ответ:**
* **Контролируемый:** значение поля хранится в `useState` и обновляется через `onChange`. Удобно для мгновенной валидации, форматирования ввода (маски телефона) и блокировки кнопки отправки.
* **Неконтролируемый:** значение живёт внутри самого DOM-элемента и забирается только при отправке формы через `ref` или `FormData`. Меньше ререндеров на больших формах.

```jsx
function FormExample() {
  // Контролируемый инпут: React управляет каждым символом
  const [email, setEmail] = useState("");

  // Неконтролируемый через FormData: ноль ререндеров при вводе
  const handleSubmit = (e) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    console.log("Пароль:", formData.get("password"));
  };

  return (
    <form onSubmit={handleSubmit}>
      <input value={email} onChange={(e) => setEmail(e.target.value)} />
      <input name="password" type="password" defaultValue="" />
      <button type="submit">Войти</button>
    </form>
  );
}
```

---

# Часть 2. React 19 (Что нового нужно знать для собеседования)

> *На собеседовании можно смело сказать: «В продакшене работал с React 18, но слежу за релизом React 19 и знаю его ключевые фичи: Actions, `useActionState`, `useOptimistic`, API `use()`, упрощение `ref` без `forwardRef` и React Compiler».*

### 11. `ref` теперь обычный проп — `forwardRef` больше не нужен
**Вопрос:** Как упростилась передача `ref` в функциональные компоненты в React 19?  
**Ответ:** Раньше для передачи `ref` в кастомный компонент приходилось оборачивать его в `forwardRef((props, ref) => ...)`. В React 19 `ref` передаётся как обычный проп, а `forwardRef` объявлен устаревшим (deprecated).

```jsx
// ❌ Так делали в React 18:
// const MyInput = forwardRef((props, ref) => <input ref={ref} {...props} />);

// ✅ Так делают в React 19: ref — обычный проп
function MyInput({ placeholder, ref }) {
  return <input ref={ref} placeholder={placeholder} />;
}
```

---

### 12. Actions и хук `useActionState` (работа с формами без ручного `isLoading` и `error`)
**Вопрос:** Как в React 19 упростилась обработка асинхронных форм?  
**Ответ:** В `<form action={fn}>` теперь можно передавать асинхронные функции (Actions). Хук `useActionState` сам отслеживает состояние загрузки (`isPending`), хранит последний результат/ошибку и автоматически сбрасывает неконтролируемые поля формы после успешной отправки.

```jsx
import { useActionState } from "react";

async function updateNameAction(prevState, formData) {
  const name = formData.get("name");
  if (!name) return { error: "Имя не может быть пустым" };
  await saveToServer(name);
  return { error: null, success: true };
}

function ProfileForm() {
  // Заменяет сразу три useState: data, isPending и error
  const [state, submitAction, isPending] = useActionState(updateNameAction, { error: null });

  return (
    <form action={submitAction}>
      <input name="name" disabled={isPending} />
      <button type="submit" disabled={isPending}>
        {isPending ? "Сохранение..." : "Сохранить"}
      </button>
      {state.error && <p style={{ color: "red" }}>{state.error}</p>}
    </form>
  );
}
```

---

### 13. Хук `useOptimistic` (оптимистичный UI из коробки)
**Вопрос:** Как в React 19 реализовать мгновенный отклик интерфейса (например, лайк или отправку сообщения) до ответа сервера?  
**Ответ:** Хук `useOptimistic` показывает временное «оптимистичное» состояние, пока идёт асинхронный Action. Как только запрос завершится (успешно или с ошибкой), React автоматически синхронизирует UI с реальным стейтом (или откатит изменение при ошибке).

```jsx
import { useOptimistic } from "react";

function LikeButton({ likes, onLike }) {
  const [optimisticLikes, addOptimisticLike] = useOptimistic(
    likes,
    (currentLikes, amount) => currentLikes + amount
  );

  async function handleLike() {
    addOptimisticLike(1); // Мгновенно меняем счётчик в UI на +1
    await onLike();       // Ждём реальный ответ сервера; если упадёт — счётчик сам откатится
  }

  return <button onClick={handleLike}>❤️ {optimisticLikes}</button>;
}
```

---

### 14. Новый API `use()` — чтение промисов и контекста внутри условий
**Вопрос:** Чем новый API `use()` в React 19 отличается от обычных хуков?  
**Ответ:** `use` — это не хук, а специальная функция, поэтому её **можно вызывать внутри `if` и циклов**. Она умеет две вещи:
1. Читать контекст `use(ThemeContext)` по условию (замена `useContext`).
2. Разворачивать промисы прямо во время рендера в связке с `<Suspense>` (компонент приостановится, пока промис не резолвится).

```jsx
import { use } from "react";

function UserProfile({ userPromise, showTheme }) {
  // ✅ В отличие от хуков, use() можно вызывать внутри if!
  if (showTheme) {
    const theme = use(ThemeContext);
    console.log(theme);
  }

  // ✅ Читаем промис прямо в рендере (ошибки поймает ErrorBoundary, загрузку — Suspense)
  const user = use(userPromise);
  return <h1>Привет, {user.name}</h1>;
}
```

---

### 15. React Compiler (автоматическая мемоизация) и `<Context>` как провайдер
**Вопрос:** Что такое React Compiler и как изменился рендер контекста в React 19?  
**Ответ:**
1. **React Compiler** (отдельный плагин сборки, вышедший вместе с экосистемой React 19) анализирует код на этапе компиляции и **сам расставляет мемоизацию**, избавляя от необходимости вручную писать `useMemo`, `useCallback` и `React.memo`.
2. **Контекст без `.Provider`:** в React 19 можно рендерить `<ThemeContext value="dark">` напрямую вместо `<ThemeContext.Provider value="dark">`.
