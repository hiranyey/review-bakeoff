<script>
  import { goto } from "$app/navigation";
  import { page } from "$app/stores";
  import { api } from "$lib/api";
  import { formatWhen, parseTags, STATUS_LABELS } from "$lib/format";

  let article = $state(null);
  let title = $state("");
  let summary = $state("");
  let url = $state("");
  let tags = $state("");
  let status = $state("unread");
  let rating = $state("");
  let error = $state("");
  let loading = $state(true);
  let saving = $state(false);

  let articleId = $derived(Number($page.params.id));

  function fill(next) {
    article = next;
    title = next.title;
    summary = next.summary || "";
    url = next.url;
    tags = next.tags.join(", ");
    status = next.status;
    rating = next.rating ? String(next.rating) : "";
  }

  async function load(id) {
    loading = true;
    error = "";
    try {
      fill(await api.article(id));
    } catch (err) {
      article = null;
      error = err.message;
    } finally {
      loading = false;
    }
  }

  $effect(() => {
    if (articleId) load(articleId);
  });

  async function onSubmit(event) {
    event.preventDefault();
    error = "";
    saving = true;
    try {
      fill(
        await api.updateArticle(articleId, {
          url: url.trim(),
          title: title.trim(),
          summary: summary.trim() || null,
          status,
          rating: rating ? Number(rating) : null,
          tags: parseTags(tags),
        }),
      );
    } catch (err) {
      error = err.message;
    } finally {
      saving = false;
    }
  }

  async function onDelete() {
    if (!confirm("Remove this article from Folio?")) return;
    error = "";
    try {
      await api.deleteArticle(articleId);
      await goto("/");
    } catch (err) {
      error = err.message;
    }
  }
</script>

{#if loading}
  <p class="muted">Loading…</p>
{:else if !article}
  <p class="error">{error || "Article not found"}</p>
{:else}
  <p class="muted">
    Saved {formatWhen(article.created_at)}
    {#if article.read_at}
      · Read {formatWhen(article.read_at)}
    {/if}
    · {article.word_count} words in the summary
  </p>
  <h1>{article.title}</h1>

  <form class="stack panel" onsubmit={onSubmit}>
    {#if error}
      <p class="error">{error}</p>
    {/if}
    <label>
      Link
      <input type="url" required bind:value={url} />
    </label>
    <label>
      Title
      <input required bind:value={title} maxlength="300" />
    </label>
    <label>
      Summary
      <textarea bind:value={summary} maxlength="4000"></textarea>
    </label>
    <label>
      Tags
      <input bind:value={tags} />
    </label>
    <div class="row">
      <label>
        Status
        <select bind:value={status}>
          {#each Object.entries(STATUS_LABELS) as [value, label]}
            <option {value}>{label}</option>
          {/each}
        </select>
      </label>
      <label>
        Rating
        <select bind:value={rating}>
          <option value="">None</option>
          {#each [1, 2, 3, 4, 5] as score}
            <option value={String(score)}>{score}</option>
          {/each}
        </select>
      </label>
    </div>
    <div class="actions">
      <button class="button" type="submit" disabled={saving}>
        {saving ? "Saving…" : "Save changes"}
      </button>
      <button class="button danger" type="button" onclick={onDelete}>Delete</button>
      <a class="button secondary" href={article.url} target="_blank" rel="noreferrer">Open link</a>
    </div>
  </form>
{/if}
