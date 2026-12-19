#!/usr/bin/env python3
"""Make a game GUI for Roblox from a description: a Luau module that builds the HUD and windows, and a
picture of the layout. Standard library only.

    rbx_gui.py list                               # themes, card colours, what a spec can hold
    rbx_gui.py example-spec > gui.json            # a simulator HUD with a shop, an inventory and a confirm dialog
    rbx_gui.py make --spec gui.json --out src/client/Gui.luau --preview gui.png
    rbx_gui.py make --spec gui.json --theme dark --out src/client/Gui.luau

The style is the one simulator and tycoon games use: chunky rounded panels, thick dark outlines, bright
gradients, a darker lip under every button, bold rounded type with a stroke, big touch targets. Three themes
(bubbly, dark, candy); every colour can be overridden in the spec.

The module is client-side. Require it from a LocalScript:
    local Gui = require(path.Gui)
    Gui.mount()
    Gui.onAction(function(window, id) ... end)     -- a card, HUD button or dialog button was pressed
    Gui.open("shop")   Gui.close()   Gui.setValue("coins", 1250)   Gui.setBar("xp", 40, 100)   Gui.notify("Saved!")
It only shows things and reports presses. Buying, saving and validating belong on the server.

Icons are emoji by default (they render in Roblox text); give "image": "rbxassetid://..." on any item for a real
icon. The preview picture is a layout mock drawn here: its type and icons are stand-ins, not Roblox rendering.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _raster as R

THEMES = {
    "bubbly": {"panel": "#FFFFFF", "panel2": "#EEF3FF", "outline": "#1B2440", "header": "#FF3B3B", "header2": "#D91E2E", "title": "#FFFFFF",
               "text": "#1B2440", "muted": "#5B6787", "accent": "#FFC928", "accent2": "#F59E0B", "good": "#3DDC55", "good2": "#17A538",
               "close": "#FF3B3B", "close2": "#C81D25", "pill": "#1B2440", "bar": "#22D3EE", "dim": "#0B1020", "font": "FredokaOne"},
    "dark": {"panel": "#1B1F2B", "panel2": "#12151E", "outline": "#07080C", "header": "#FFC928", "header2": "#F08A00", "title": "#FFFFFF",
             "text": "#FFFFFF", "muted": "#A3ACC2", "accent": "#FFC928", "accent2": "#F08A00", "good": "#4ADE50", "good2": "#16A34A",
             "close": "#FF3B4E", "close2": "#C81D25", "pill": "#0B0D14", "bar": "#4ADE50", "dim": "#000000", "font": "FredokaOne"},
    "candy": {"panel": "#FFF4FB", "panel2": "#FFE1F4", "outline": "#3B1255", "header": "#B14CFF", "header2": "#7E22CE", "title": "#FFFFFF",
              "text": "#3B1255", "muted": "#8A5AA8", "accent": "#FF5FB7", "accent2": "#E11D8F", "good": "#34D399", "good2": "#059669",
              "close": "#FF5F7E", "close2": "#E11D48", "pill": "#3B1255", "bar": "#FF5FB7", "dim": "#1A0626", "font": "FredokaOne"},
}
CARD = {  # top colour, bottom colour
    "green": ("#6BEA5C", "#1FA83A"), "blue": ("#5CC8FF", "#1D7BE0"), "purple": ("#C77DFF", "#7B2CBF"), "orange": ("#FFB347", "#F26A1B"),
    "yellow": ("#FFE45C", "#F5A80B"), "red": ("#FF7B7B", "#DC2626"), "pink": ("#FF9AD5", "#E1309A"), "teal": ("#5EEAD4", "#0E9F92"),
    "grey": ("#C9D2E3", "#7C879E"), "dark": ("#3B4358", "#1E2333"),
}
FONTS = ("FredokaOne", "LuckiestGuy", "BuilderSansExtraBold", "GothamBold", "Bangers")
ANCHORS = ("left", "right", "top", "bottom")

EXAMPLE = {
    "name": "Gui",
    "theme": "bubbly",
    "hud": {
        "buttons": [
            {"id": "shop", "icon": "\U0001F6D2", "label": "Shop", "color": "red", "opens": "shop"},
            {"id": "pets", "icon": "\U0001F43E", "label": "Pets", "color": "orange", "opens": "pets", "badge": "3"},
            {"id": "rebirth", "icon": "\U0001F504", "label": "Rebirth", "color": "purple"},
            {"id": "gift", "icon": "\U0001F381", "label": "Gifts", "color": "pink", "badge": "!"},
            {"id": "codes", "icon": "\U0001F3AB", "label": "Codes", "color": "blue"},
            {"id": "settings", "icon": "\u2699\ufe0f", "label": "Settings", "color": "grey"},
        ],
        "values": [
            {"id": "gems", "icon": "\U0001F48E", "value": "0", "color": "blue", "anchor": "right"},
            {"id": "coins", "icon": "\U0001FA99", "value": "0", "color": "yellow", "anchor": "right"},
        ],
        "main": {"id": "cash", "value": "$0", "color": "green"},
        "bar": {"id": "xp", "label": "Lvl. 1", "value": 0, "max": 100},
    },
    "windows": [
        {"id": "shop", "title": "SHOP", "icon": "\U0001F6D2", "sections": [
            {"layout": "banner", "items": [
                {"id": "starter_pack", "icon": "\u2B50", "title": "STARTER PACK", "text": "A great offer to get going!", "price": "R$ 29", "color": "teal"}]},
            {"title": "Game passes", "layout": "grid", "columns": 3, "items": [
                {"id": "triple_hatch", "icon": "\U0001F95A", "title": "Triple Hatch", "price": "R$ 149", "color": "purple"},
                {"id": "auto_hatch", "icon": "\u26A1", "title": "Auto Hatch", "price": "R$ 99", "color": "blue"},
                {"id": "extra_pet", "icon": "\U0001F431", "title": "Extra Pet", "price": "R$ 79", "color": "orange"}]},
            {"title": "Coins", "layout": "grid", "columns": 3, "items": [
                {"id": "coins_small", "icon": "\U0001FA99", "title": "1,000 Coins", "price": "R$ 9", "color": "yellow"},
                {"id": "coins_medium", "icon": "\U0001F4B0", "title": "5,000 Coins", "price": "R$ 39", "color": "yellow"},
                {"id": "coins_large", "icon": "\U0001F3C6", "title": "25,000 Coins", "price": "R$ 99", "color": "yellow"}]},
            {"layout": "banner", "items": [
                {"id": "double_cash", "icon": "\U0001F4B5", "title": "X2 CASH", "text": "Double the money you earn", "price": "R$ 199", "color": "green"}]},
        ]},
        {"id": "pets", "title": "PETS", "icon": "\U0001F43E", "sections": [
            {"title": "Equipped 3/4", "layout": "grid", "columns": 4, "items": [
                {"id": "pet_1", "icon": "\U0001F436", "title": "Doggy", "tag": "Common", "color": "grey"},
                {"id": "pet_2", "icon": "\U0001F431", "title": "Kitty", "tag": "Rare", "color": "blue"},
                {"id": "pet_3", "icon": "\U0001F432", "title": "Dragon", "tag": "Epic", "color": "purple"},
                {"id": "pet_4", "icon": "\U0001F984", "title": "Unicorn", "tag": "Legendary", "color": "yellow"}]},
        ]},
    ],
    "dialogs": [
        {"id": "confirm_buy", "title": "Hey!", "text": "Would you like to buy this?", "buttons": [
            {"id": "yes", "text": "Buy", "color": "green"}, {"id": "no", "text": "Cancel", "color": "red"}]},
    ],
}


# ------------------------------------------------------------------ checking
def check(spec):
    if not isinstance(spec, dict):
        raise ValueError("the spec must be an object")
    theme = spec.get("theme", "bubbly")
    if theme not in THEMES:
        raise ValueError("theme must be one of %s" % ", ".join(THEMES))
    colors = dict(THEMES[theme])
    for k, v in (spec.get("colors") or {}).items():
        if k not in colors or k == "font":
            raise ValueError("colors: unknown key %r (keys: %s)" % (k, ", ".join(k2 for k2 in colors if k2 != "font")))
        R.colour(v)
        colors[k] = v
    font = spec.get("font", colors["font"])
    if font not in FONTS:
        raise ValueError("font must be one of %s" % ", ".join(FONTS))
    colors["font"] = font
    ids = set()

    def need_id(obj, what):
        i = obj.get("id")
        if not isinstance(i, str) or not i or not all(c.isalnum() or c == "_" for c in i):
            raise ValueError("%s needs an \"id\" of letters, digits and _" % what)
        return i

    def col(obj, default):
        c = obj.get("color", default)
        if c not in CARD:
            raise ValueError("color %r: use one of %s" % (c, ", ".join(CARD)))
        return c

    def txt(v, limit, what):
        v = "" if v is None else str(v)
        if len(v) > limit or "\n" in v:
            raise ValueError("%s is too long (max %d characters, one line)" % (what, limit))
        return v
    out = {"colors": colors, "hud": {"buttons": [], "values": [], "main": None, "bar": None}, "windows": [], "dialogs": []}
    hud = spec.get("hud") or {}
    if len(hud.get("buttons") or []) > 10:
        raise ValueError("at most 10 HUD buttons: more than that hides the game on a phone")
    for b in hud.get("buttons") or []:
        out["hud"]["buttons"].append({"id": need_id(b, "a HUD button"), "icon": txt(b.get("icon", "\u2B50"), 8, "icon"), "image": txt(b.get("image", ""), 80, "image"),
                                      "label": txt(b.get("label", ""), 12, "HUD label"), "color": col(b, "blue"), "opens": txt(b.get("opens", ""), 40, "opens"),
                                      "badge": txt(b.get("badge", ""), 3, "badge")})
    for v in hud.get("values") or []:
        if v.get("anchor", "right") not in ("left", "right"):
            raise ValueError("a HUD value's anchor is \"left\" or \"right\"")
        out["hud"]["values"].append({"id": need_id(v, "a HUD value"), "icon": txt(v.get("icon", "\U0001FA99"), 8, "icon"), "image": txt(v.get("image", ""), 80, "image"),
                                     "value": txt(v.get("value", "0"), 14, "value"), "color": col(v, "yellow")})
    if len(out["hud"]["values"]) > 4:
        raise ValueError("at most 4 HUD values")
    if hud.get("main"):
        m = hud["main"]
        out["hud"]["main"] = {"id": need_id(m, "the main value"), "value": txt(m.get("value", "0"), 16, "value"), "color": col(m, "green")}
    if hud.get("bar"):
        b = hud["bar"]
        out["hud"]["bar"] = {"id": need_id(b, "the bar"), "label": txt(b.get("label", ""), 16, "bar label"), "value": float(b.get("value", 0)),
                             "max": max(1e-6, float(b.get("max", 100)))}
    for w in spec.get("windows") or []:
        wid = need_id(w, "a window")
        if wid in ids:
            raise ValueError("two windows are called %r" % wid)
        ids.add(wid)
        win = {"id": wid, "title": txt(w.get("title", wid.upper()), 20, "window title"), "icon": txt(w.get("icon", ""), 8, "icon"), "sections": []}
        for sct in w.get("sections") or []:
            layout = sct.get("layout", "grid")
            if layout not in ("grid", "banner"):
                raise ValueError("section layout is \"grid\" or \"banner\"")
            cols = int(sct.get("columns", 3))
            if not 2 <= cols <= 5:
                raise ValueError("a grid has 2 to 5 columns")
            items = []
            for it in sct.get("items") or []:
                items.append({"id": need_id(it, "an item"), "icon": txt(it.get("icon", "\u2B50"), 8, "icon"), "image": txt(it.get("image", ""), 80, "image"),
                              "title": txt(it.get("title", ""), 22, "item title"), "text": txt(it.get("text", ""), 44, "item text"),
                              "price": txt(it.get("price", ""), 12, "price"), "tag": txt(it.get("tag", ""), 12, "tag"), "color": col(it, "blue")})
            if not items:
                raise ValueError("window %s has a section without items" % wid)
            win["sections"].append({"title": txt(sct.get("title", ""), 28, "section title"), "layout": layout, "columns": cols, "items": items})
        if not win["sections"]:
            raise ValueError("window %s needs at least one section" % wid)
        out["windows"].append(win)
    for d in spec.get("dialogs") or []:
        did = need_id(d, "a dialog")
        if did in ids:
            raise ValueError("%r is used twice" % did)
        ids.add(did)
        buttons = [{"id": need_id(b, "a dialog button"), "text": txt(b.get("text", "OK"), 12, "button text"), "color": col(b, "green")} for b in d.get("buttons") or []]
        if not 1 <= len(buttons) <= 3:
            raise ValueError("a dialog has 1 to 3 buttons")
        out["dialogs"].append({"id": did, "title": txt(d.get("title", ""), 20, "dialog title"), "text": txt(d.get("text", ""), 90, "dialog text"), "buttons": buttons})
    for b in out["hud"]["buttons"]:
        if b["opens"] and b["opens"] not in ids:
            raise ValueError("HUD button %s opens %r, which is not a window or dialog" % (b["id"], b["opens"]))
    if not (out["hud"]["buttons"] or out["windows"] or out["dialogs"] or out["hud"]["values"]):
        raise ValueError("the spec is empty: give it a hud, windows or dialogs")
    return out


# ------------------------------------------------------------------ Luau
def lstr(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def rgb(h):
    r, g, b, _ = R.colour(h)
    return "Color3.fromRGB(%d, %d, %d)" % (round(r * 255), round(g * 255), round(b * 255))


def lua_value(v, indent):
    pad = "\t" * indent
    if isinstance(v, dict):
        if not v:
            return "{}"
        return "{\n" + "".join("%s\t%s = %s,\n" % (pad, k, lua_value(v[k], indent + 1)) for k in v) + pad + "}"
    if isinstance(v, list):
        if not v:
            return "{}"
        return "{\n" + "".join("%s\t%s,\n" % (pad, lua_value(x, indent + 1)) for x in v) + pad + "}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return ("%.4f" % v).rstrip("0").rstrip(".") or "0"
    if v is None:
        return "nil"
    return lstr(v)


RUNTIME = r'''
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local FONT = Font.fromEnum(Enum.Font[THEME.font])
local REFERENCE = Vector2.new(1920, 1080) -- sizes below are pixels at this resolution; UIScale fits them to the screen

local Gui = {}
local screen: ScreenGui? = nil
local scales: { UIScale } = {}
local panels: { [string]: Frame } = {}
local valueLabels: { [string]: TextLabel } = {}
local bars: { [string]: { fill: Frame, label: TextLabel?, text: string } } = {}
local listeners: { (string, string) -> () } = {}
local openName: string? = nil
local dim: TextButton? = nil
local toastHolder: Frame? = nil

local function new(class: string, props: { [string]: any }, parent: Instance?): any
	local inst = Instance.new(class)
	for key, value in props do
		(inst :: any)[key] = value
	end
	inst.Parent = parent
	return inst
end

local function corner(parent: Instance, radius: number)
	new("UICorner", { CornerRadius = UDim.new(0, radius) }, parent)
end

local function stroke(parent: Instance, thickness: number, color: Color3?)
	new("UIStroke", {
		Thickness = thickness,
		Color = color or THEME.outline,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		LineJoinMode = Enum.LineJoinMode.Round,
	}, parent)
end

local function gradient(parent: Instance, top: Color3, bottom: Color3)
	new("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = 90 }, parent)
end

local function label(parent: Instance, text: string, size: number, color: Color3, props: { [string]: any }?): TextLabel
	local l = new("TextLabel", {
		BackgroundTransparency = 1,
		Text = text,
		TextSize = size,
		TextColor3 = color,
		FontFace = FONT,
		TextWrapped = true,
		Size = UDim2.fromScale(1, 1),
	}, parent)
	for key, value in props or {} do
		(l :: any)[key] = value
	end
	return l
end

-- White text with a dark outline: readable on any colour.
local function outlined(l: TextLabel, thickness: number)
	new("UIStroke", { Thickness = thickness, Color = THEME.outline, LineJoinMode = Enum.LineJoinMode.Round }, l)
end

local function icon(parent: Instance, item: { [string]: any }, size: number): Instance
	if item.image and item.image ~= "" then
		return new("ImageLabel", {
			BackgroundTransparency = 1,
			Image = item.image,
			ScaleType = Enum.ScaleType.Fit,
			Size = UDim2.fromOffset(size, size),
		}, parent)
	end
	return new("TextLabel", {
		BackgroundTransparency = 1,
		Text = item.icon or "",
		TextSize = size * 0.8,
		FontFace = FONT,
		Size = UDim2.fromOffset(size, size),
	}, parent)
end

local function fire(source: string, id: string)
	for _, listener in listeners do
		task.spawn(listener, source, id)
	end
end

-- A chunky button: a dark lip underneath, a coloured face that sinks into it when pressed.
local function button(parent: Instance, size: UDim2, top: Color3, bottom: Color3, radius: number, onPress: () -> ()): (TextButton, Frame)
	local holder = new("TextButton", {
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		Size = size,
	}, parent)
	local lip = new("Frame", {
		BackgroundColor3 = THEME.outline,
		Position = UDim2.fromOffset(0, 6),
		Size = UDim2.new(1, 0, 1, 0),
	}, holder)
	corner(lip, radius)
	stroke(lip, 4)
	local face = new("Frame", { BackgroundColor3 = Color3.new(1, 1, 1), Size = UDim2.fromScale(1, 1) }, holder)
	corner(face, radius)
	stroke(face, 4)
	gradient(face, top, bottom)
	local grow = new("UIScale", {}, holder)
	local quick = TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	holder.MouseEnter:Connect(function()
		TweenService:Create(grow, quick, { Scale = 1.05 }):Play()
	end)
	holder.MouseLeave:Connect(function()
		TweenService:Create(grow, quick, { Scale = 1 }):Play()
		TweenService:Create(face, quick, { Position = UDim2.fromOffset(0, 0) }):Play()
	end)
	holder.MouseButton1Down:Connect(function()
		TweenService:Create(face, quick, { Position = UDim2.fromOffset(0, 5) }):Play()
	end)
	holder.MouseButton1Up:Connect(function()
		TweenService:Create(face, quick, { Position = UDim2.fromOffset(0, 0) }):Play()
	end)
	holder.Activated:Connect(onPress)
	return holder, face
end

local function fitScale()
	local camera = Workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else REFERENCE
	local fit = math.min(view.X / REFERENCE.X, view.Y / REFERENCE.Y)
	-- phones: a little larger than a straight fit so buttons stay easy to hit
	if math.min(view.X, view.Y) < 600 then
		fit *= 1.35
	end
	for _, s in scales do
		s.Scale = fit
	end
end

local function group(name: string, anchor: Vector2, position: UDim2, size: UDim2): Frame
	local g = new("Frame", {
		Name = name,
		BackgroundTransparency = 1,
		AnchorPoint = anchor,
		Position = position,
		Size = size,
	}, screen)
	table.insert(scales, new("UIScale", {}, g))
	return g
end

local function card(parent: Instance, source: string, item: { [string]: any }, banner: boolean)
	local colors = CARD[item.color]
	local holder, face = button(parent, if banner then UDim2.new(1, 0, 0, 170) else UDim2.fromOffset(0, 0), colors[1], colors[2], 22, function()
		fire(source, item.id)
	end)
	holder.Name = item.id
	new("UIPadding", {
		PaddingTop = UDim.new(0, 12), PaddingBottom = UDim.new(0, 12), PaddingLeft = UDim.new(0, 14), PaddingRight = UDim.new(0, 14),
	}, face)
	if banner then
		local art = icon(face, item, 130) :: GuiObject
		art.AnchorPoint = Vector2.new(0, 0.5)
		art.Position = UDim2.new(0, 6, 0.5, 0)
		outlined(label(face, item.title, 44, Color3.new(1, 1, 1), {
			Position = UDim2.fromOffset(160, 0), Size = UDim2.new(1, -420, 0, 60), TextXAlignment = Enum.TextXAlignment.Left,
		}), 4)
		outlined(label(face, item.text, 26, Color3.new(1, 1, 1), {
			Position = UDim2.fromOffset(160, 62), Size = UDim2.new(1, -420, 0, 70), TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
		}), 3)
	else
		local art = icon(face, item, 110) :: GuiObject
		art.AnchorPoint = Vector2.new(0.5, 0)
		art.Position = UDim2.new(0.5, 0, 0, 0)
		outlined(label(face, item.title, 26, Color3.new(1, 1, 1), {
			AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, if item.price ~= "" or item.tag ~= "" then -54 else 0),
			Size = UDim2.new(1, 0, 0, 34), TextScaled = true,
		}), 3)
	end
	local footer = if item.price ~= "" then item.price else item.tag
	if footer ~= "" then
		local pill = new("Frame", {
			BackgroundColor3 = Color3.new(1, 1, 1),
			AnchorPoint = if banner then Vector2.new(1, 0.5) else Vector2.new(0.5, 1),
			Position = if banner then UDim2.new(1, 0, 0.5, 0) else UDim2.new(0.5, 0, 1, 0),
			Size = if banner then UDim2.fromOffset(220, 70) else UDim2.new(1, 0, 0, 46),
		}, face)
		corner(pill, 23)
		stroke(pill, 3)
		if item.price ~= "" then
			gradient(pill, THEME.accent, THEME.accent2)
		else
			gradient(pill, THEME.pill, THEME.pill)
		end
		outlined(label(pill, footer, if banner then 34 else 26, Color3.new(1, 1, 1)), 3)
	end
end

local function closeButton(parent: Instance, onPress: () -> ())
	local holder, face = button(parent, UDim2.fromOffset(76, 76), THEME.close, THEME.close2, 20, onPress)
	holder.Name = "Close"
	holder.AnchorPoint = Vector2.new(1, 0)
	holder.Position = UDim2.new(1, 22, 0, -22)
	holder.ZIndex = 5
	outlined(label(face, "X", 44, Color3.new(1, 1, 1)), 4)
end

local function panel(name: string, title: string, titleIcon: string, size: Vector2): (Frame, Frame)
	local root = group(name, Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(size.X, size.Y))
	root.Visible = false
	root.ZIndex = 10
	local body = new("Frame", { Name = "Body", BackgroundColor3 = THEME.panel, Size = UDim2.fromScale(1, 1) }, root)
	corner(body, 34)
	stroke(body, 7)
	gradient(body, THEME.panel, THEME.panel2)
	local header = new("Frame", { Name = "Header", BackgroundColor3 = Color3.new(1, 1, 1), Size = UDim2.new(1, 0, 0, 104) }, root)
	corner(header, 34)
	stroke(header, 7)
	gradient(header, THEME.header, THEME.header2)
	-- square off the header's lower corners so it sits flush on the body
	local flat = new("Frame", { BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, Position = UDim2.new(0, 0, 1, -34), Size = UDim2.new(1, 0, 0, 34) }, header)
	gradient(flat, THEME.header2, THEME.header2)
	local text = if titleIcon ~= "" then titleIcon .. "  " .. title else title
	outlined(label(header, text, 56, THEME.title, {
		Position = UDim2.fromOffset(40, 0), Size = UDim2.new(1, -150, 1, 0), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 2,
	}), 5)
	closeButton(root, function()
		Gui.close()
	end)
	panels[name] = root
	return root, body
end

local function buildWindow(def: { [string]: any })
	local _, body = panel(def.id, def.title, def.icon, Vector2.new(1120, 760))
	local scroll = new("ScrollingFrame", {
		Name = "Content",
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.fromOffset(28, 124),
		Size = UDim2.new(1, -56, 1, -152),
		CanvasSize = UDim2.fromOffset(0, 0),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 12,
		ScrollBarImageColor3 = THEME.header,
	}, body)
	new("UIListLayout", { Padding = UDim.new(0, 18), SortOrder = Enum.SortOrder.LayoutOrder }, scroll)
	new("UIPadding", {
		PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 16), PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 24),
	}, scroll)
	local order = 0
	for _, section in def.sections do
		if section.title ~= "" then
			order += 1
			label(scroll, section.title, 34, THEME.text, {
				Size = UDim2.new(1, 0, 0, 44), TextXAlignment = Enum.TextXAlignment.Left, LayoutOrder = order,
			})
		end
		order += 1
		if section.layout == "banner" then
			for _, item in section.items do
				order += 1
				local holder = new("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, 180), LayoutOrder = order }, scroll)
				card(holder, def.id, item, true)
			end
		else
			local columns = section.columns
			local gap = 18
			local width = (1120 - 56 - 32 - gap * (columns - 1)) / columns
			local rows = math.ceil(#section.items / columns)
			local height = width * 0.95
			local grid = new("Frame", {
				BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, rows * (height + gap + 6)), LayoutOrder = order,
			}, scroll)
			for index, item in section.items do
				local col = (index - 1) % columns
				local row = math.floor((index - 1) / columns)
				local cell = new("Frame", {
					BackgroundTransparency = 1,
					Position = UDim2.fromOffset(col * (width + gap), row * (height + gap + 6)),
					Size = UDim2.fromOffset(width, height),
				}, grid)
				card(cell, def.id, item, false)
				local made = cell:FindFirstChild(item.id) :: GuiObject?
				if made then
					made.Size = UDim2.fromScale(1, 1)
				end
			end
		end
	end
end

local function buildDialog(def: { [string]: any })
	local root, body = panel(def.id, def.title, "", Vector2.new(720, 420))
	label(body, def.text, 38, THEME.text, { Position = UDim2.fromOffset(40, 124), Size = UDim2.new(1, -80, 0, 150) })
	local count = #def.buttons
	local width = math.min(260, (720 - 80 - 24 * (count - 1)) / count)
	local total = width * count + 24 * (count - 1)
	for index, b in def.buttons do
		local colors = CARD[b.color]
		local holder, face = button(body, UDim2.fromOffset(width, 84), colors[1], colors[2], 24, function()
			fire(def.id, b.id)
			Gui.close()
		end)
		holder.Name = b.id
		holder.Position = UDim2.new(0.5, -total / 2 + (index - 1) * (width + 24), 1, -128)
		outlined(label(face, b.text, 38, Color3.new(1, 1, 1)), 4)
	end
	root.Name = def.id
end

local function buildHud()
	if #DATA.hud.buttons > 0 then
		local columns = if #DATA.hud.buttons > 4 then 2 else 1
		local rows = math.ceil(#DATA.hud.buttons / columns)
		local left = group("HudButtons", Vector2.new(0, 0.5), UDim2.new(0, 24, 0.5, 0), UDim2.fromOffset(columns * 136, rows * 150))
		for index, b in DATA.hud.buttons do
			local col = (index - 1) % columns
			local row = math.floor((index - 1) / columns)
			local colors = CARD[b.color]
			local holder, face = button(left, UDim2.fromOffset(112, 112), colors[1], colors[2], 28, function()
				fire("hud", b.id)
				if b.opens ~= "" then
					Gui.toggle(b.opens)
				end
			end)
			holder.Name = b.id
			holder.Position = UDim2.fromOffset(col * 136 + 8, row * 150)
			local art = icon(face, b, 84) :: GuiObject
			art.AnchorPoint = Vector2.new(0.5, 0.5)
			art.Position = UDim2.fromScale(0.5, 0.5)
			if b.label ~= "" then
				outlined(label(holder, b.label, 26, Color3.new(1, 1, 1), {
					AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, 2), Size = UDim2.fromOffset(150, 32),
				}), 3)
			end
			if b.badge ~= "" then
				local badge = new("Frame", {
					BackgroundColor3 = THEME.close, AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 12, 0, -12),
					Size = UDim2.fromOffset(42, 42), ZIndex = 3,
				}, holder)
				corner(badge, 21)
				stroke(badge, 3)
				label(badge, b.badge, 26, Color3.new(1, 1, 1), { ZIndex = 4 })
			end
		end
	end
	if #DATA.hud.values > 0 then
		local right = group("HudValues", Vector2.new(1, 0), UDim2.new(1, -24, 0, 24), UDim2.fromOffset(300, #DATA.hud.values * 84))
		for index, v in DATA.hud.values do
			local pill = new("Frame", {
				Name = v.id, BackgroundColor3 = THEME.pill, Position = UDim2.fromOffset(0, (index - 1) * 84), Size = UDim2.fromOffset(300, 68),
			}, right)
			corner(pill, 34)
			stroke(pill, 4)
			local art = icon(pill, v, 64) :: GuiObject
			art.Position = UDim2.fromOffset(4, 2)
			local colors = CARD[v.color]
			local text = label(pill, v.value, 36, colors[1], {
				Position = UDim2.fromOffset(74, 0), Size = UDim2.new(1, -96, 1, 0), TextXAlignment = Enum.TextXAlignment.Right, TextWrapped = false,
			})
			valueLabels[v.id] = text
		end
	end
	local main, bar = DATA.hud.main, DATA.hud.bar
	if main or bar then
		local bottom = group("HudBottom", Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -24), UDim2.fromOffset(620, 150))
		if main then
			local colors = CARD[main.color]
			local pill = new("Frame", {
				Name = main.id, BackgroundColor3 = Color3.new(1, 1, 1), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 0),
				Size = UDim2.fromOffset(340, 84),
			}, bottom)
			corner(pill, 42)
			stroke(pill, 5)
			gradient(pill, colors[1], colors[2])
			local text = label(pill, main.value, 48, Color3.new(1, 1, 1), { TextWrapped = false })
			outlined(text, 4)
			valueLabels[main.id] = text
		end
		if bar then
			local track = new("Frame", {
				Name = bar.id, BackgroundColor3 = THEME.pill, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 0),
				Size = UDim2.fromOffset(620, 34),
			}, bottom)
			corner(track, 17)
			stroke(track, 4)
			local fill = new("Frame", { BackgroundColor3 = THEME.bar, Size = UDim2.fromScale(math.clamp(bar.value / bar.max, 0, 1), 1) }, track)
			corner(fill, 17)
			local text = label(track, "", 24, Color3.new(1, 1, 1), { ZIndex = 2 })
			outlined(text, 3)
			bars[bar.id] = { fill = fill, label = text, text = bar.label }
			Gui.setBar(bar.id, bar.value, bar.max)
		end
	end
end

-- Builds everything once. Call it from a LocalScript after the character's PlayerGui exists.
function Gui.mount()
	if screen then
		return
	end
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	screen = new("ScreenGui", {
		Name = DATA.name,
		ResetOnSpawn = false,
		IgnoreGuiInset = false,
		ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		DisplayOrder = 10,
	}, playerGui)
	dim = new("TextButton", {
		Name = "Dim", Text = "", AutoButtonColor = false, BackgroundColor3 = THEME.dim, BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1), Visible = false, ZIndex = 5,
	}, screen)
	;(dim :: TextButton).Activated:Connect(function()
		Gui.close()
	end)
	buildHud()
	for _, def in DATA.windows do
		buildWindow(def)
	end
	for _, def in DATA.dialogs do
		buildDialog(def)
	end
	toastHolder = group("Toasts", Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 30), UDim2.fromOffset(700, 300))
	new("UIListLayout", { Padding = UDim.new(0, 10), HorizontalAlignment = Enum.HorizontalAlignment.Center }, toastHolder)
	fitScale()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fitScale)
	end
end

-- listener(source, id): source is "hud", a window id or a dialog id.
function Gui.onAction(listener: (string, string) -> ())
	table.insert(listeners, listener)
end

function Gui.close()
	local name = openName
	if not name then
		return
	end
	openName = nil
	local root = panels[name]
	local scale = root:FindFirstChildOfClass("UIScale") :: UIScale
	local target = scale.Scale
	local tween = TweenService:Create(scale, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = target * 0.8 })
	tween:Play()
	if dim then
		TweenService:Create(dim, TweenInfo.new(0.14), { BackgroundTransparency = 1 }):Play()
	end
	tween.Completed:Once(function()
		if openName ~= name then
			root.Visible = false
		end
		scale.Scale = target
		if dim and not openName then
			dim.Visible = false
		end
	end)
end

function Gui.open(name: string)
	local root = panels[name]
	if not root then
		warn(`Gui.open: there is no window or dialog called "{name}"`)
		return
	end
	if openName == name then
		return
	end
	if openName then
		panels[openName].Visible = false
	end
	openName = name
	fitScale()
	local scale = root:FindFirstChildOfClass("UIScale") :: UIScale
	local target = scale.Scale
	scale.Scale = target * 0.75
	root.Visible = true
	if dim then
		dim.Visible = true
		TweenService:Create(dim, TweenInfo.new(0.18), { BackgroundTransparency = 0.45 }):Play()
	end
	TweenService:Create(scale, TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = target }):Play()
end

function Gui.toggle(name: string)
	if openName == name then
		Gui.close()
	else
		Gui.open(name)
	end
end

-- Text of a HUD value or the main value, by id. Pass a number or ready-made text.
function Gui.setValue(id: string, value: number | string)
	local target = valueLabels[id]
	if not target then
		warn(`Gui.setValue: there is no value called "{id}"`)
		return
	end
	target.Text = tostring(value)
	local pop = target:FindFirstChildOfClass("UIScale") or new("UIScale", {}, target)
	pop.Scale = 1.25
	TweenService:Create(pop, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

function Gui.setBar(id: string, value: number, max: number, text: string?)
	local bar = bars[id]
	if not bar then
		warn(`Gui.setBar: there is no bar called "{id}"`)
		return
	end
	local share = math.clamp(value / math.max(max, 1e-6), 0, 1)
	TweenService:Create(bar.fill, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = UDim2.fromScale(share, 1) }):Play()
	if text then
		bar.text = text
	end
	if bar.label then
		bar.label.Text = `{bar.text}   {math.floor(value)}/{math.floor(max)}`
	end
end

-- A short message at the top of the screen that removes itself.
function Gui.notify(text: string, seconds: number?)
	if not toastHolder then
		return
	end
	local toast = new("Frame", { BackgroundColor3 = THEME.pill, Size = UDim2.fromOffset(620, 70) }, toastHolder)
	corner(toast, 35)
	stroke(toast, 4)
	label(toast, text, 30, Color3.new(1, 1, 1), { TextWrapped = false })
	local grow = new("UIScale", { Scale = 0.6 }, toast)
	TweenService:Create(grow, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	task.delay(seconds or 2.5, function()
		local out = TweenService:Create(grow, TweenInfo.new(0.15), { Scale = 0 })
		out:Play()
		out.Completed:Once(function()
			toast:Destroy()
		end)
	end)
end

return Gui
'''


def module(data, name):
    c = data["colors"]
    lines = ["--!strict",
             "-- Generated by rbx_gui.py (roblox-devkit). Client-side: require from a LocalScript, then Gui.mount().",
             "-- It shows things and reports presses (Gui.onAction). Purchases and saves are decided on the server.",
             "",
             "local THEME = {"]
    for k in c:
        lines.append("\t%s = %s," % (k, lstr(c[k]) if k == "font" else rgb(c[k])))
    lines += ["}", "", "local CARD: { [string]: { Color3 } } = {"]
    used = set()

    def walk(o):
        if isinstance(o, dict):
            if "color" in o:
                used.add(o["color"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    for k in sorted(used):
        lines.append("\t%s = { %s, %s }," % (k, rgb(CARD[k][0]), rgb(CARD[k][1])))
    lines += ["}", ""]
    payload = {"name": name, "hud": {"buttons": data["hud"]["buttons"], "values": data["hud"]["values"], "main": data["hud"]["main"], "bar": data["hud"]["bar"]},
               "windows": data["windows"], "dialogs": data["dialogs"]}
    lines.append("local DATA: any = " + lua_value(payload, 0))
    return "\n".join(lines) + "\n" + RUNTIME


# ------------------------------------------------------------------ preview (a layout mock)
FONT5 = {
    "A": "01110100011000111111100011000110001", "B": "11110100011000111110100011000111110", "C": "01111100001000010000100001000001111",
    "D": "11110100011000110001100011000111110", "E": "11111100001000011110100001000011111", "F": "11111100001000011110100001000010000",
    "G": "01111100001000010011100011000101111", "H": "10001100011000111111100011000110001", "I": "11111001000010000100001000010011111",
    "J": "00111000010000100001000011000101110", "K": "10001100101010011000101001001010001", "L": "10000100001000010000100001000011111",
    "M": "10001110111010110101100011000110001", "N": "10001110011010110011100011000110001", "O": "01110100011000110001100011000101110",
    "P": "11110100011000111110100001000010000", "Q": "01110100011000110001101011001001101", "R": "11110100011000111110101001001010001",
    "S": "01111100001000001110000010000111110", "T": "11111001000010000100001000010000100", "U": "10001100011000110001100011000101110",
    "V": "10001100011000110001100010101000100", "W": "10001100011000110101101011101110001", "X": "10001100010101000100010101000110001",
    "Y": "10001100010101000100001000010000100", "Z": "11111000010001000100010001000011111",
    "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
    "3": "11110000010000101110000010000111110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
    "6": "01110100001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010000101110", "$": "00100011111010001110001011111000100", ".": "00000000000000000000000000110001100",
    ",": "00000000000000000000001100010001000", "!": "00100001000010000100001000000000100", "?": "01110100010000100010001000000000100",
    ":": "00000011000110000000011000110000000", "/": "00001000010001000100010001000010000", "-": "00000000000000011111000000000000000",
    "+": "00000001000010011111001000010000000", "%": "11001110010001000100010001001110011", "'": "00100001000000000000000000000000000",
}


def draw_text(cv, text, cx, cy, px, rgba, outline=None, align="center"):
    """Blocky stand-in type: px is the size of one font pixel."""
    text = "".join(ch for ch in str(text).upper() if ch in FONT5 or ch == " ")
    width = len(text) * 6 * px - px
    x0 = cx - width / 2.0 if align == "center" else cx if align == "left" else cx - width
    y0 = cy - 3.5 * px
    passes = ([(outline, px * 0.9)] if outline else []) + [(rgba, 0)]
    for col, grow in passes:
        for i, ch in enumerate(text):
            bits = FONT5.get(ch)
            if not bits:
                continue
            for r in range(7):
                for c in range(5):
                    if bits[r * 5 + c] == "1":
                        ax, ay = x0 + (i * 6 + c) * px - grow, y0 + r * px - grow
                        bx, by = ax + px + 2 * grow, ay + px + 2 * grow
                        for yy in range(max(0, int(ay)), min(cv.h, int(by) + 1)):
                            row = yy * cv.w
                            for xx in range(max(0, int(ax)), min(cv.w, int(bx) + 1)):
                                cv.px[row + xx] = [col[0], col[1], col[2], 1.0]


def rrect(cv, x, y, w, h, radius, top, bottom=None, outline=None, ow=0.0):
    cx, cy = x + w / 2.0, y + h / 2.0
    if outline and ow > 0:
        cv.fill(R.sd_box(cx, cy, w / 2.0 + ow, h / 2.0 + ow, radius + ow), (x - ow, y - ow, x + w + ow, y + h + ow), R.colour(outline))
    cv.fill(R.sd_box(cx, cy, w / 2.0, h / 2.0, radius), (x, y, x + w, y + h), R.colour(top), R.colour(bottom) if bottom else None)


def render_preview(data, path, show=None, width=960):
    k = width / 1920.0
    W, H = width, int(1080 * k)
    cv = R.Canvas(W, H)
    c = data["colors"]
    cv.fill(lambda x, y: -1.0, (0, 0, W, H * 0.45), R.colour("#6EC6FF"), R.colour("#BFE6FF"))
    cv.fill(lambda x, y: -1.0, (0, H * 0.45, W, H), R.colour("#6FBF5B"), R.colour("#4E9A43"))
    white = (1, 1, 1, 1)
    out = R.colour(c["outline"])

    def btn(x, y, w, h, rad, col, text=None, size=3):
        rrect(cv, x * k, (y + 6) * k, w * k, h * k, rad * k, c["outline"], None, c["outline"], 4 * k)
        rrect(cv, x * k, y * k, w * k, h * k, rad * k, CARD[col][0] if col in CARD else col[0], CARD[col][1] if col in CARD else col[1], c["outline"], 4 * k)
        if text:
            draw_text(cv, text, (x + w / 2.0) * k, (y + h / 2.0) * k, size * k, white, out)

    def blob(x, y, r):
        cv.fill(R.sd_circle(x * k, y * k, r * k), ((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), (1, 1, 1, 0.85))
    hud = data["hud"]
    n = len(hud["buttons"])
    if n:
        cols = 2 if n > 4 else 1
        rows = (n + cols - 1) // cols
        top = 540 - rows * 150 / 2.0
        for i, b in enumerate(hud["buttons"]):
            x, y = 24 + (i % cols) * 136 + 8, top + (i // cols) * 150
            btn(x, y, 112, 112, 28, b["color"])
            blob(x + 56, y + 56, 30)
            if b["label"]:
                draw_text(cv, b["label"], (x + 56) * k, (y + 132) * k, 3 * k, white, out)
            if b["badge"]:
                rrect(cv, (x + 82) * k, (y - 12) * k, 42 * k, 42 * k, 21 * k, c["close"], None, c["outline"], 3 * k)
                draw_text(cv, b["badge"], (x + 103) * k, (y + 9) * k, 3 * k, white)
    for i, v in enumerate(hud["values"]):
        x, y = 1920 - 24 - 300, 24 + i * 84
        rrect(cv, x * k, y * k, 300 * k, 68 * k, 34 * k, c["pill"], None, c["outline"], 4 * k)
        blob(x + 36, y + 34, 22)
        draw_text(cv, v["value"], (x + 280) * k, (y + 34) * k, 4 * k, R.colour(CARD[v["color"]][0]), None, "right")
    if hud["main"]:
        m = hud["main"]
        rrect(cv, 790 * k, 906 * k, 340 * k, 84 * k, 42 * k, CARD[m["color"]][0], CARD[m["color"]][1], c["outline"], 5 * k)
        draw_text(cv, m["value"], 960 * k, 948 * k, 5 * k, white, out)
    if hud["bar"]:
        b = hud["bar"]
        rrect(cv, 650 * k, 1022 * k, 620 * k, 34 * k, 17 * k, c["pill"], None, c["outline"], 4 * k)
        share = max(0.04, min(1.0, b["value"] / b["max"]))
        rrect(cv, 650 * k, 1022 * k, 620 * k * share, 34 * k, 17 * k, c["bar"])
        draw_text(cv, "%s %d/%d" % (b["label"], b["value"], b["max"]), 960 * k, 1039 * k, 2.5 * k, white, out)
    target = None
    for w in data["windows"] + data["dialogs"]:
        if show and w["id"] == show:
            target = w
    if show and not target:
        raise ValueError("--show %s: there is no window or dialog with that id" % show)
    if target is None and data["windows"]:
        target = data["windows"][0]
    if target:
        dimc = R.colour(c["dim"])
        cv.fill(lambda x, y: -1.0, (0, 0, W, H), (dimc[0], dimc[1], dimc[2], 0.45))
        is_dialog = "buttons" in target
        pw, ph = (720, 420) if is_dialog else (1120, 760)
        px0, py0 = 960 - pw / 2.0, 540 - ph / 2.0
        rrect(cv, px0 * k, py0 * k, pw * k, ph * k, 34 * k, c["panel"], c["panel2"], c["outline"], 7 * k)
        rrect(cv, px0 * k, py0 * k, pw * k, 104 * k, 34 * k, c["header"], c["header2"], c["outline"], 7 * k)
        cv.fill(lambda x, y: -1.0, (px0 * k, (py0 + 70) * k, (px0 + pw) * k, (py0 + 104) * k), R.colour(c["header2"]))
        draw_text(cv, target["title"], (px0 + 40) * k, (py0 + 52) * k, 7 * k, R.colour(c["title"]), out, "left")
        btn(px0 + pw - 54, py0 - 22, 76, 76, 20, (c["close"], c["close2"]), "X", 5)
        if is_dialog:
            draw_text(cv, target["text"][:34], 960 * k, (py0 + 200) * k, 3.5 * k, R.colour(c["text"]))
            cnt = len(target["buttons"])
            bw = min(260, (720 - 80 - 24 * (cnt - 1)) / cnt)
            total = bw * cnt + 24 * (cnt - 1)
            for i, b in enumerate(target["buttons"]):
                btn(960 - total / 2.0 + i * (bw + 24), py0 + ph - 128, bw, 84, 24, b["color"], b["text"], 4.5)
        else:
            y = py0 + 124 + 8
            limit = py0 + ph - 28
            inner = pw - 56 - 32
            x0 = px0 + 28 + 8
            for sct in target["sections"]:
                if sct["title"]:
                    if y + 44 > limit:
                        break
                    draw_text(cv, sct["title"], x0 * k, (y + 22) * k, 4 * k, R.colour(c["text"]), None, "left")
                    y += 44 + 18
                if sct["layout"] == "banner":
                    for it in sct["items"]:
                        if y + 170 > limit:
                            break
                        btn(x0, y, inner, 170, 22, it["color"])
                        blob(x0 + 85, y + 85, 52)
                        draw_text(cv, it["title"], (x0 + 174) * k, (y + 48) * k, 5.5 * k, white, out, "left")
                        draw_text(cv, it["text"][:30], (x0 + 174) * k, (y + 100) * k, 3 * k, white, out, "left")
                        if it["price"] or it["tag"]:
                            rrect(cv, (x0 + inner - 234) * k, (y + 50) * k, 220 * k, 70 * k, 23 * k, c["accent"], c["accent2"], c["outline"], 3 * k)
                            draw_text(cv, it["price"] or it["tag"], (x0 + inner - 124) * k, (y + 85) * k, 4 * k, white, out)
                        y += 180 + 18
                else:
                    cols = sct["columns"]
                    gap = 18
                    cw = (inner - gap * (cols - 1)) / cols
                    ch = cw * 0.95
                    for i, it in enumerate(sct["items"]):
                        cx0, cy0 = x0 + (i % cols) * (cw + gap), y + (i // cols) * (ch + gap + 6)
                        if cy0 + ch > limit:
                            continue
                        btn(cx0, cy0, cw, ch, 22, it["color"])
                        blob(cx0 + cw / 2.0, cy0 + 62, 42)
                        foot = it["price"] or it["tag"]
                        draw_text(cv, it["title"][:int(cw / 20)], (cx0 + cw / 2.0) * k, (cy0 + ch - (86 if foot else 34)) * k, 3 * k, white, out)
                        if foot:
                            pc = (c["accent"], c["accent2"]) if it["price"] else (c["pill"], c["pill"])
                            rrect(cv, (cx0 + 14) * k, (cy0 + ch - 58) * k, (cw - 28) * k, 46 * k, 23 * k, pc[0], pc[1], c["outline"], 3 * k)
                            draw_text(cv, foot, (cx0 + cw / 2.0) * k, (cy0 + ch - 35) * k, 3 * k, white, out)
                    y += ((len(sct["items"]) + cols - 1) // cols) * (ch + gap + 6) + 18
    cv.save(path)


def main():
    ap = argparse.ArgumentParser(description="Make a Roblox GUI (Luau module and layout picture) from a spec.")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("example-spec")
    m = sub.add_parser("make")
    m.add_argument("--spec", required=True)
    m.add_argument("--out", help="the Luau module to write")
    m.add_argument("--preview", help="a PNG picture of the layout")
    m.add_argument("--show", help="which window or dialog the picture shows (default: the first window)")
    m.add_argument("--theme", choices=sorted(THEMES))
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            print("themes: " + ", ".join(THEMES))
            print("card colours: " + ", ".join(CARD))
            print("fonts: " + ", ".join(FONTS))
            print("theme colour keys: " + ", ".join(k for k in THEMES["bubbly"] if k != "font"))
            print("spec: name, theme, font, colors {key: #hex}, hud {buttons[], values[], main, bar}, windows[] {id, title, icon, sections[]}, dialogs[]")
            print("  hud button: id, icon (emoji) or image (rbxassetid://), label, color, opens (window id), badge")
            print("  section: title, layout grid|banner, columns 2-5, items[] {id, icon|image, title, text, price | tag, color}")
            print("  dialog: id, title, text, buttons[] {id, text, color}")
            return 0
        if a.cmd == "example-spec":
            print(json.dumps(EXAMPLE, indent=1, ensure_ascii=False))
            return 0
        if a.cmd == "make":
            with open(a.spec, encoding="utf-8") as f:
                spec = json.load(f)
            if a.theme:
                spec["theme"] = a.theme
            data = check(spec)
            name = str(spec.get("name", "Gui"))
            if not name.isidentifier():
                sys.exit("error: name must be letters, digits and _")
            if not a.out and not a.preview:
                sys.exit("error: give --out (the Luau module), --preview (a picture), or both")
            if a.out:
                os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
                with open(a.out, "w", encoding="utf-8") as f:
                    f.write(module(data, name))
                print("%s  %d HUD buttons, %d windows, %d dialogs" % (a.out, len(data["hud"]["buttons"]), len(data["windows"]), len(data["dialogs"])))
            if a.preview:
                render_preview(data, a.preview, a.show)
                print("%s  (layout mock: type and icons are stand-ins)" % a.preview)
            return 0
    except (ValueError, OSError) as e:
        sys.exit("error: %s" % e)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
