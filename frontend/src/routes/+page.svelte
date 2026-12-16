<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api";
  import { STATUS_LABELS } from "$lib/format";

  const perPage = 8;
  const filters = [
    { id: "", label: "All" },
    { id: "unread", label: "Unread" },
    { id: "reading", label: "Reading" },
    { id: "read", label: "Read" },
  ];

  let items = $state([]);
  let total = $state(0);
  let page = $state(1);
  let status = $state("");
  let q = $state("");
  let tag = $state("");
  let error = $state("");
  let loading = $state(true);

  async function load() {
    loading = true;
    error = "";
    try {
      const data = await api.articles({
        status,
        q,
        tag,
        page,
        per_page: perPage,
      });
      items = data.items;
      total = data.total;
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  }

  onMount(load);

  function search(event) {
    event.preventDefault();
    page = 1;
    load();
  }

  function setStatus(next) {
    status = next;
    page = 1;
    load();
  }

  function setTag(next) {
    tag = tag === next ? "" : next;
    page = 1;
    load();
  }

  function go(next) {
    page = next;
    load();
  }

  let pageCount = $derived(Math.max(1, Math.ceil(total / perPage)));
</script>

<h1>Reading list</h1>
<p class="lede">Articles you meant to finish.</p>

<form class="toolbar" onsubmit={search}>
  <input
    type="search"
    placeholder="Search title or summary"
    bind:value={q}
    aria-label="Search articles"
  />
  <button class="button" type="submit">Search</button>
  {#if tag}
    <button class="chip" type="button" onclick={() => setTag(tag)}>
      Tag: {tag} ×
    </button>
  {/if}
</form>

<div class="chips" role="group" aria-label="Filter by status">
  {#each filters as filter}
    <button
      class="chip"
      type="button"
      aria-pressed={status === filter.id}
      onclick={() => setStatus(filter.id)}
    >
      {filter.label}
    </button>
  {/each}
</div>

{#if error}
  <p class="error">{error}</p>
{:else if loading}
  <p class="muted">Loading…</p>
{:else if items.length === 0}
  <p class="empty">Nothing saved yet. When you add an article, it will show up here.</p>
{:else}
  {#each items as article (article.id)}
    <article class="card">
      <div class="spread">
        <h2><a href="/articles/{article.id}">{article.title}</a></h2>
        <span class="pill {article.status}">{STATUS_LABELS[article.status]}</span>
      </div>
      {#if article.excerpt}
        <p class="muted">{article.excerpt}</p>
      {/if}
      <div class="meta">
        {#each article.tags as name}
          <button class="tag" type="button" onclick={() => setTag(name)}>{name}</button>
        {/each}
        {#if article.rating}
          <span class="muted">Rated {article.rating}/5</span>
        {/if}
      </div>
    </article>
  {/each}

  <div class="pager">
    <button class="button secondary" type="button" disabled={page <= 1} onclick={() => go(page - 1)}>
      Previous
    </button>
    <span class="muted">Page {page} of {pageCount}</span>
    <button
      class="button secondary"
      type="button"
      disabled={page >= pageCount}
      onclick={() => go(page + 1)}
    >
      Next
    </button>
  </div>
{/if}
