<script>
  import "../app.css";

  let { children } = $props();
</script>

<div class="shell">
  <header class="top">
    <a class="brand" href="/">Folio</a>
    <nav>
      <a href="/">Reading</a>
      <a href="/lists">Lists</a>
      <a href="/stats">Stats</a>
      <a href="/new">Save article</a>
    </nav>
  </header>
  {@render children()}
</div>
