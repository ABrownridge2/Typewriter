#!/usr/bin/env -S gjs -m

import GLib from "gi://GLib";
import Gtk from "gi://Gtk?version=4.0";
import WebKit from "gi://WebKit?version=6.0";
import Gio from "gi://Gio";

import * as pandoc from "./pandoc.js";

const loop = new GLib.MainLoop(null, false);

Gtk.init();

getStdin()
  .then(async (stdin) => {
    const data = JSON.parse(stdin);
    const output = await pandoc.filter(data, mermaid);
    print(JSON.stringify(output));
  })
  .catch(logError)
  .finally(() => {
    loop.quit();
  });

async function getStdin() {
  Gio._promisify(Gio.OutputStream.prototype, "splice_async", "splice_finish");

  const input_stream = new Gio.UnixInputStream({ fd: 0 });
  const output_stream = Gio.MemoryOutputStream.new_resizable();

  await output_stream.splice_async(
    input_stream,
    Gio.OutputStreamSpliceFlags.CLOSE_TARGET |
      Gio.OutputStreamSpliceFlags.CLOSE_SOURCE,
    GLib.PRIORITY_DEFAULT,
    null
  );

  const bytes = output_stream.steal_as_bytes();
  return decode(bytes.toArray());
}

function decode(data) {
  return new TextDecoder().decode(data);
}

const file = Gio.File.new_for_uri(import.meta.url)
  .get_parent()
  .resolve_relative_path("./mermaid@9.0.3/mermaid.min.js");
const mermaid_source = decode(file.load_contents(null)[1]);
const html = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <script>${mermaid_source}</script>
</head>
<body>
</body>
</html>
`.trim();

function render(graph) {
  return new Promise((resolve, reject) => {
    const network_session = WebKit.NetworkSession.new_ephemeral();
    const web_view = new WebKit.WebView({
      network_session,
    });

    web_view.connect("load-changed", (_self, load_event) => {
      if (load_event !== WebKit.LoadEvent.FINISHED) return;
      onLoadFinished();
    });

    function onLoadFinished() {
      const id = `mermaid-${GLib.random_int()}`;
      const script = `mermaid.mermaidAPI.render("${id}", \`${graph.replaceAll(
        "`",
        "\\`"
      )}\`);`;

      web_view.evaluate_javascript(
        script, // script
        -1, // length
        null, // world_name
        null, // source_uri
        null, // cancellable
        (_self, async_result) => {
          let result;
          try {
            result = web_view
              .evaluate_javascript_finish(async_result)
              ?.to_string();
          } catch (err) {
            reject(err);
            return;
          }

          resolve(result);
        }
      );
    }

    web_view.load_html(html, null);
  });
}

async function mermaid({ t: type, c: value }) {
  if (type !== "CodeBlock") return null;
  if (value[0][1][0] !== "mermaid") return null;

  const graph = value[1];
  if (!graph) return null;

  let svg;
  try {
    svg = await render(graph);
  } catch (err) {
    // logError(err)
    return null;
  }

  return pandoc.Para([pandoc.RawInline("html", svg)]);
}

loop.run();
