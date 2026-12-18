// A small TodoMVC-spec app. Each `bug("<id>")` branch is a defect the eval
// server can switch on, so a golden issue has a known broken and fixed build.
(function () {
  "use strict";

  const BUGS = new Set(window.BUGS || []);
  const bug = (id) => BUGS.has(id);
  const STORAGE_KEY = "todos-issue2test";

  const $ = (sel) => document.querySelector(sel);
  const newTodo = $(".new-todo");
  const main = $(".main");
  const footer = $(".footer");
  const list = $(".todo-list");
  const toggleAll = $(".toggle-all");
  const count = $(".todo-count");
  const clearCompleted = $(".clear-completed");

  let todos = load();
  let nextId = todos.reduce((m, t) => Math.max(m, t.id), 0) + 1;

  function load() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
    } catch {
      return [];
    }
  }

  function save() {
    if (bug("no-persist")) return;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(todos));
  }

  function filter() {
    return (location.hash.replace(/^#\/?/, "") || "all");
  }

  function visible() {
    const f = filter();
    if (f === "active") return bug("active-filter-shows-all") ? todos : todos.filter((t) => !t.completed);
    if (f === "completed") return todos.filter((t) => t.completed);
    return todos;
  }

  function render() {
    list.replaceChildren(...visible().map(renderItem));

    const active = todos.filter((t) => !t.completed).length;
    const completed = todos.length - active;
    const shown = bug("count-completed") ? todos.length : active;
    const word = shown === 1 && !bug("plural") ? "item" : "items";
    count.innerHTML = `<strong>${shown}</strong> ${word} left`;

    main.hidden = footer.hidden = todos.length === 0;
    toggleAll.checked = todos.length > 0 && active === 0;
    clearCompleted.hidden = completed === 0;

    const f = filter();
    document.querySelectorAll(".filters a").forEach((a) => {
      const target = a.getAttribute("href").replace(/^#\/?/, "") || "all";
      a.classList.toggle("selected", target === f);
    });
  }

  function renderItem(todo) {
    const li = document.createElement("li");
    li.dataset.id = todo.id;
    if (todo.completed) li.classList.add("completed");

    const view = document.createElement("div");
    view.className = "view";

    const toggle = document.createElement("input");
    toggle.className = "toggle";
    toggle.type = "checkbox";
    toggle.checked = todo.completed;
    toggle.setAttribute("aria-label", `Toggle ${todo.title}`);
    toggle.addEventListener("change", () => {
      todo.completed = toggle.checked;
      save();
      render();
    });

    const label = document.createElement("label");
    label.textContent = todo.title;
    label.addEventListener("dblclick", () => startEdit(li, todo));

    const destroy = document.createElement("button");
    destroy.className = "destroy";
    destroy.textContent = "×";
    destroy.setAttribute("aria-label", `Delete ${todo.title}`);
    destroy.addEventListener("click", () => remove(todo));

    view.append(toggle, label, destroy);
    li.append(view);
    return li;
  }

  function startEdit(li, todo) {
    li.classList.add("editing");
    const input = document.createElement("input");
    input.className = "edit";
    input.value = todo.title;
    let done = false;

    const finish = (commit) => {
      if (done) return;
      done = true;
      if (commit) {
        const title = input.value.trim();
        if (title || bug("edit-empty-keeps")) todo.title = title;
        else todos = todos.filter((t) => t !== todo);
        save();
      }
      render();
    };

    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") finish(true);
      if (e.key === "Escape") finish(bug("escape-saves"));
    });
    input.addEventListener("blur", () => finish(true));
    li.append(input);
    input.focus();
  }

  function remove(todo) {
    todos = todos.filter((t) => t !== todo);
    save();
    render();
  }

  newTodo.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const title = bug("no-trim") ? newTodo.value : newTodo.value.trim();
    if (!title.trim() && !bug("allow-empty")) return;
    todos.push({ id: nextId++, title, completed: false });
    newTodo.value = "";
    save();
    render();
  });

  toggleAll.addEventListener("change", () => {
    const value = bug("toggle-all-one-way") ? true : toggleAll.checked;
    todos.forEach((t) => (t.completed = value));
    save();
    render();
  });

  clearCompleted.addEventListener("click", () => {
    todos = bug("clear-removes-active") ? [] : todos.filter((t) => !t.completed);
    save();
    render();
  });

  window.addEventListener("hashchange", render);
  render();
})();
