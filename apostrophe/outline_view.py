# Copyright (C) 2026, Mathieu Carrolle <tetrasdev@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranties of
# MERCHANTABILITY, SATISFACTORY QUALITY, or FITNESS FOR A PARTICULAR
# PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <http://www.gnu.org/licenses/>.
# END LICENSE
import logging

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Gio, GObject, Adw
from .markup_regex import HEADER, HEADER_UNDER


class HeaderItem(GObject.Object):
    def __init__(self, text, level, line_num):
        super().__init__()
        self.text = text
        self.level = level
        self.line_num = line_num


LOGGER = logging.getLogger('apostrophe')


@Gtk.Template(resource_path='/org/gnome/gitlab/somas/Apostrophe/ui/OutlineView.ui')
class OutlineView(Adw.Bin):
    __gtype_name__ = "OutlineView"

    list_view = Gtk.Template.Child()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.model = Gtk.StringList()
        self.items: Gio.ListStore[HeaderItem] = Gio.ListStore.new(item_type=HeaderItem)

        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_factory_setup)
        factory.connect("bind", self._on_factory_bind)

        self.selection_model = Gtk.SingleSelection(model=self.items)
        self.list_view.set_model(self.selection_model)
        self.list_view.set_factory(factory)
        self.list_view.connect("activate", self._on_item_activated)

        self.text_view = None

    def _on_factory_setup(self, factory, list_item):
        label = Gtk.Label(xalign=0)
        # label.set_ellipsize(Gtk.PangoEllipsizeMode.END)
        # label.set_ellipsize(Gtk.ShortcutLabel)
        list_item.set_child(label)

    def _on_factory_bind(self, factory, list_item):
        item = list_item.get_item()
        label = list_item.get_child()
        label.set_label(item.text)
        label.set_margin_start(item.level * 12)
        if item.level == 1:
            label.add_css_class("title-4")
        else:
            label.remove_css_class("title-4")

    def _on_item_activated(self, list_view, position):
        item = self.items.get_item(position)
        if self.text_view and item:
            buffer = self.text_view.get_buffer()
            _, cursor_iterator = buffer.get_iter_at_line(item.line_num)
            buffer.place_cursor(cursor_iterator)
            self.text_view.scroll_to_iter(cursor_iterator, 0.0, True, 0.0, 0.0)
            self.text_view.grab_focus()

    def set_text_view(self, text_view):
        self.text_view = text_view
        self.text_view.get_buffer().connect("changed", self.update)
        self.update()

    def update(self, *args):
        if not self.text_view:
            LOGGER.info("No text view set for outline view, skipping update")
            return

        buffer = self.text_view.get_buffer()
        text = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)

        self.items.remove_all()
        # Standard # headers
        for match in HEADER.finditer(text):
            LOGGER.info("Header found " + match.group('text'))
            level = len(match.group('level'))
            header_text = match.group('text').strip()
            # Calculate line number
            line_num = text.count('\n', 0, match.start())
            self.items.append(HeaderItem(header_text, level, line_num))

        # Setext headers (underlined)
        for match in HEADER_UNDER.finditer(text):
            header_text = match.group('text').strip()
            # HEADER_UNDER matches both = (level 1) and - (level 2)
            # We need to check which one it is
            match_str = match.group(0)
            level = 1 if '=' in match_str.split('\n')[-2] else 2
            line_num = text.count('\n', 0, match.start())
            self.items.append(HeaderItem(header_text, level, line_num))

        # Sort items by line number as finditer might not preserve document order
        # if we combine multiple regex (though here we append them sequentially)
        # Actually, it's better to sort them to be sure.
        sorted_items = sorted(list(self.items), key=lambda x: x.line_num)
        self.items.remove_all()
        for item in sorted_items:
            self.items.append(item)
