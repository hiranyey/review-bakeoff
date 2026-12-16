<script>
  import { goto } from "$app/navigation";
  import { page } from "$app/stores";
  import { api } from "$lib/api";
  import { STATUS_LABELS } from "$lib/format";

  const STAR_SVG =
    '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.6l2.6 6.2 6.7.6-5.1 4.4 1.6 6.6L12 16.9 6.2 20.4l1.6-6.6L2.7 9.4l6.7-.6L12 2.6z"/></svg>';

  const perPage = 20;

  let list = $state(null);
  let items = $state([]);
  let library = $state([]);
  let articleId = $state("");
  let nextName = $state("");
  let error = $state("");
  let loading = $state(true);
  let pageNumber = $state(1);
  let readCount = items.filter((item) => item.status === "read").length;

  let listId = $derived(Number($page.params.id));
  let pageCount = $derived(
    list ? Math.max(1, Math.ceil(list.item_total / perPage)) : 1,
  );

  async function load(id, currentPage) {
    loading = true;
    error = "";
    try {
      const data = await api.list(id, { page: currentPage, per_page: perPage });
      list = data;
      items = data.items;
      nextName = data.name;
      const shelf = await api.articles({ per_page: 50 });
      library = shelf.items;
    } catch (err) {
      list = null;
      error = err.message;
    } finally {
      loading = false;
    }
  }

  $effect(() => {
    const id = listId;
    const currentPage = pageNumber;
    if (id) load(id, currentPage);
  });

  async function onAdd(event) {
    event.preventDefault();
    error = "";
    try {
      await api.addToList(listId, Number(articleId));
      articleId = "";
      await load(listId, pageNumber);
    } catch (err) {
      error = err.message;
    }
  }

  async function onRemove(id) {
    error = "";
    try {
      await api.removeFromList(listId, id);
      await load(listId, pageNumber);
    } catch (err) {
      error = err.message;
    }
  }

  async function onRename(event) {
    event.preventDefault();
    error = "";
    try {
      const updated = await api.renameList(listId, { name: nextName.trim() });
      list = { ...list, name: updated.name, updated_at: updated.updated_at };
      nextName = updated.name;
    } catch (err) {
      error = err.message;
    }
  }

  async function onDelete() {
    if (!list || !confirm(`Delete the list “${list.name}”? Articles stay in the library.`)) return;
    error = "";
    try {
      await api.deleteList(listId);
      await goto("/lists");
    } catch (err) {
      error = err.message;
    }
  }

  function go(next) {
    pageNumber = next;
  }
</script>

{#if loading}
  <p class="muted">Loading…</p>
{:else if !list}
  <p class="error">{error || "List not found"}</p>
{:else}
  <h1>{list.name}</h1>
  <form class="toolbar" onsubmit={onRename}>
    <input bind:value={nextName} maxlength="200" aria-label="List name" required />
    <button class="button" type="submit" disabled={nextName.trim().length === 0}>Rename</button>
  </form>
  {#if list.description}
    <p class="lede">{list.description}</p>
  {/if}
  <p class="muted">{readCount} of {list.article_count} read</p>

  <form class="toolbar" onsubmit={onAdd}>
    <select bind:value={articleId} aria-label="Article to add">
      <option value="">Add an article…</option>
      {#each library as article (article.id)}
        <option value={String(article.id)}>{article.title}</option>
      {/each}
    </select>
    <button class="button" type="submit" disabled={!articleId}>Add</button>
    <button class="button danger" type="button" onclick={onDelete}>Delete list</button>
  </form>

  {#if error}
    <p class="error">{error}</p>
  {/if}

  {#if items.length === 0}
    <p class="empty">This list is empty.</p>
  {:else}
    {#each items as item (item.article_id)}
      <article class="card">
        <div class="split">
          <div>
            <h2><a href="/articles/{item.article_id}">{item.title}</a></h2>
            <p class="muted">{item.summary.slice(0, 140)}</p>
            <div class="meta">
              <span class="pill {item.status}">{STATUS_LABELS[item.status]}</span>
              {#if item.rating}
                <span class="stars" aria-label="Rated {item.rating} out of 5">
                  {#each Array(item.rating) as _, index (index)}
                    <span class="star">{@html STAR_SVG}</span>
                  {/each}
                </span>
              {/if}
            </div>
          </div>
          <button class="button secondary" type="button" onclick={() => onRemove(item.article_id)}>
            Remove
          </button>
        </div>
      </article>
    {/each}
  {/if}

  {#if pageCount > 1}
    <div class="pager">
      <button class="button secondary" type="button" disabled={pageNumber <= 1} onclick={() => go(pageNumber - 1)}>
        Previous
      </button>
      <span class="muted">Page {pageNumber} of {pageCount}</span>
      <button
        class="button secondary"
        type="button"
        disabled={pageNumber >= pageCount}
        onclick={() => go(pageNumber + 1)}
      >
        Next
      </button>
    </div>
  {/if}
{/if}
