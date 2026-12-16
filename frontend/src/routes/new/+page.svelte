<script>
  import { goto } from "$app/navigation";
  import { api } from "$lib/api";
  import { parseTags } from "$lib/format";

  let url = $state("");
  let title = $state("");
  let summary = $state("");
  let tags = $state("");
  let status = $state("unread");
  let rating = $state("");
  let error = $state("");
  let saving = $state(false);

  async function onSubmit(event) {
    event.preventDefault();
    error = "";
    saving = true;
    try {
      const created = await api.createArticle({
        url: url.trim(),
        title: title.trim(),
        summary: summary.trim() || null,
        status,
        rating: rating ? Number(rating) : null,
        tags: parseTags(tags),
      });
      await goto(`/articles/${created.id}`);
    } catch (err) {
      error = err.message;
    } finally {
      saving = false;
    }
  }
</script>

<h1>Save an article</h1>
<p class="lede">A title and a link are enough. The summary can wait.</p>

<form class="stack panel" onsubmit={onSubmit}>
  {#if error}
    <p class="error">{error}</p>
  {/if}
  <label>
    Link
    <input type="url" required bind:value={url} placeholder="https://" />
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
    <input bind:value={tags} placeholder="essays, cities" />
  </label>
  <div class="row">
    <label>
      Status
      <select bind:value={status}>
        <option value="unread">Unread</option>
        <option value="reading">Reading</option>
        <option value="read">Read</option>
      </select>
    </label>
    <label>
      Rating
      <select bind:value={rating}>
        <option value="">None</option>
        <option value="1">1</option>
        <option value="2">2</option>
        <option value="3">3</option>
        <option value="4">4</option>
        <option value="5">5</option>
      </select>
    </label>
  </div>
  <div class="actions">
    <button class="button" type="submit" disabled={saving}>
      {saving ? "Saving…" : "Save article"}
    </button>
  </div>
</form>
