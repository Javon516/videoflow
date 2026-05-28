import { createApp } from "vue";
import { createRouter, createWebHashHistory } from "vue-router";
import App from "./App.vue";
import VideoList from "./components/VideoList.vue";
import VideoPlayer from "./components/VideoPlayer.vue";

const routes = [
  { path: "/", component: VideoList },
  { path: "/play/:videoId", component: VideoPlayer, props: true },
];

const router = createRouter({
  history: createWebHashHistory(),
  routes,
});

createApp(App).use(router).mount("#app");
