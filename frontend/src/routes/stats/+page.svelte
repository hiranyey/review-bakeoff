<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api";

  let stats = $state(null);
  let error = $state("");

  onMount(async () => {
    try {
      stats = await api.stats();
    } catch (err) {
      error = err.message;
    }
  });

  let maxCount = $derived(
    stats ? Math.max(1, ...Object.values(stats.rating_histogram)) : 1,
  );
</script>

<h1>Stats</h1>
<p class="lede">A quick look at the shelf.</p>

{#if error}
  <p class="error">{error}</p>
{:else if !stats}
  <p class="muted">Loading…</p>
{:else}
  <div class="stat-grid">
    <article class="card">
      <span class="muted">Unread</span>
      <strong>{stats.unread}</strong>
    </article>
    <article class="card">
      <span class="muted">Reading</span>
      <strong>{stats.reading}</strong>
    </article>
    <article class="card">
      <span class="muted">Read</span>
      <strong>{stats.read}</strong>
    </article>
  </div>

  <section class="panel">
    <h2>Ratings</h2>
    <p class="muted">
      {#if stats.average_rating == null}
        No ratings yet.
      {:else}
        Average {stats.average_rating} across rated articles.
      {/if}
    </p>
    <div class="bars">
      {#each Object.entries(stats.rating_histogram) as [score, count]}
        <div class="bar-row">
          <span>{score}</span>
          <div class="track">
            <div class="fill" style:width="{(count / maxCount) * 100}%"></div>
          </div>
          <span>{count}</span>
        </div>
      {/each}
    </div>
  </section>
{/if}
