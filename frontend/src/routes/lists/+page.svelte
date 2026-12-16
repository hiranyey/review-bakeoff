<script>
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { api } from "$lib/api";

  let items = $state([]);
  let name = $state("");
  let description = $state("");
  let q = $state("");
  let sort = $state("updated");
  let error = $state("");
  let loading = $state(true);

  async function load() {
    loading = true;
    error = "";
    try {
      const data = await api.lists({ q, sort });
      items = data.items;
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  }

  onMount(load);

  function onSearch(event) {
    event.preventDefault();
    load();
  }

  async function onCreate(event) {
    event.preventDefault();
    const created = await api.createList({
      name: name.trim(),
      description: description.trim() || null,
    });
    await goto(`/lists/${created.id}`);
  }
</script>

<h1>Lists</h1>
<p class="lede">Group articles you want to read together.</p>

<form class="stack panel" onsubmit={onCreate}>
  <label>
    Name
    <input required bind:value={name} maxlength="200" />
  </label>
  <label>
    Description
    <input bind:value={description} maxlength="2000" />
  </label>
  <div class="actions">
    <button class="button" type="submit" disabled={name.trim().length === 0}>Create list</button>
  </div>
</form>

<form class="toolbar" onsubmit={onSearch}>
  <input type="search" placeholder="Search lists" bind:value={q} aria-label="Search lists" />
  <select bind:value={sort} aria-label="Sort lists" onchange={load}>
    <option value="updated">Recently updated</option>
    <option value="name">Name</option>
    <option value="newest">Newest</option>
  </select>
  <button class="button" type="submit">Search</button>
</form>

{#if error}
  <p class="error">{error}</p>
{:else if loading}
  <p class="muted">Loading…</p>
{:else if items.length === 0}
  <p class="empty">No lists yet.</p>
{:else}
  {#each items as list (list.id)}
    <article class="card">
      <div class="spread">
        <h2><a href="/lists/{list.id}">{list.name}</a></h2>
        <span class="muted">{list.read_count} of {list.article_count} read</span>
      </div>
      {#if list.description}
        <p class="muted">{list.description}</p>
      {/if}
    </article>
  {/each}
{/if}
