<script setup>
import { withBase } from "vitepress";
defineProps({
  file: { type: String, required: true },
  title: { type: String, required: true },
});
</script>
<template>
  <figure
    class="tsqx-example"
    :data-source="withBase('/' + file + '.tsqx')"
    data-mode="static"
  >
    <slot :source="withBase('/' + file + '.tsqx')">
      <img :src="withBase('/' + file + '.svg')" :alt="title" />
      <figcaption>
        手册静态图 ·
        <a :href="withBase('/' + file + '.tsqx')" download
          >下载 {{ file }}.tsqx</a
        >
      </figcaption>
    </slot>
  </figure>
</template>
