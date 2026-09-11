package com.diggosplugins;

import java.awt.Color;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.Graphics2D;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;
import javax.inject.Inject;
import net.runelite.api.Actor;
import net.runelite.api.Client;
import net.runelite.api.ItemComposition;
import net.runelite.api.Perspective;
import net.runelite.api.Player;
import net.runelite.api.Point;
import net.runelite.api.coords.LocalPoint;
import net.runelite.api.kit.KitType;
import net.runelite.client.game.ItemManager;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayLayer;
import net.runelite.client.ui.overlay.OverlayPosition;
import net.runelite.client.ui.overlay.OverlayPriority;
import net.runelite.client.ui.overlay.outline.ModelOutlineRenderer;

public class IndicatorOverlay
extends Overlay {
    private final Client client;
    private final IndicatorConfig config;
    private final ModelOutlineRenderer outlineRenderer;
    private final ItemManager itemManager;

    @Inject
    public IndicatorOverlay(Client client, IndicatorConfig config, ModelOutlineRenderer outlineRenderer, ItemManager itemManager) {
        this.client = client;
        this.config = config;
        this.outlineRenderer = outlineRenderer;
        this.itemManager = itemManager;
        this.setPosition(OverlayPosition.DYNAMIC);
        this.setPriority(OverlayPriority.HIGH);
        this.setLayer(OverlayLayer.ABOVE_SCENE);
    }

    public Dimension render(Graphics2D graphics) {
        List playerNames = Arrays.stream(this.config.playerNames().split(",")).map(String::trim).filter(s -> !s.isEmpty()).map(String::toLowerCase).collect(Collectors.toList());
        List itemNames = Arrays.stream(this.config.itemNames().split(",")).map(String::trim).filter(s -> !s.isEmpty()).map(String::toLowerCase).collect(Collectors.toList());
        for (Player player : this.client.getPlayers()) {
            if (player == null || player.getName() == null || player.getPlayerComposition() == null) continue;
            boolean nameMatch = playerNames.contains(player.getName().toLowerCase());
            boolean gearMatch = false;
            for (KitType kitType : KitType.values()) {
                ItemComposition itemComp;
                int itemId = player.getPlayerComposition().getEquipmentId(kitType);
                if (itemId == -1 || (itemComp = this.client.getItemDefinition(itemId)) == null || !itemNames.contains(itemComp.getName().toLowerCase())) continue;
                gearMatch = true;
                break;
            }
            long totalPrice = 0L;
            for (KitType kitType : KitType.values()) {
                int itemId = player.getPlayerComposition().getEquipmentId(kitType);
                if (itemId == -1) continue;
                totalPrice += (long)this.itemManager.getItemPrice(itemId);
            }
            boolean shouldHighlight = nameMatch || gearMatch;
            int minThreshold = this.config.minValueForHighlight();
            if (minThreshold > 0 && totalPrice >= (long)minThreshold) {
                shouldHighlight = true;
            }
            if (!shouldHighlight) continue;
            this.outlineRenderer.drawOutline((Actor)player, 2, this.config.highlightColor(), 1);
            String priceStr = this.formatPrice(totalPrice, this.config.useShortPriceFormat());
            this.drawNameWithPrice(graphics, (Actor)player, this.config.highlightColor(), priceStr);
        }
        return null;
    }

    private void drawNameWithPrice(Graphics2D graphics, Actor actor, Color colour, String priceStr) {
        String name = actor.getName();
        if (name == null) {
            return;
        }
        Object text = name;
        if (priceStr != null && !priceStr.isEmpty()) {
            text = name + " (" + priceStr + ")";
        }
        int zOffset = actor.getLogicalHeight() + 40;
        Point textLoc = Perspective.getCanvasTextLocation((Client)this.client, (Graphics2D)graphics, (LocalPoint)actor.getLocalLocation(), (String)text, (int)zOffset);
        if (textLoc == null) {
            return;
        }
        graphics.setFont(new Font("Arial", 1, 12));
        graphics.setColor(Color.BLACK);
        graphics.drawString((String)text, textLoc.getX() + 1, textLoc.getY() + 1);
        graphics.drawString((String)text, textLoc.getX() - 1, textLoc.getY() + 1);
        graphics.drawString((String)text, textLoc.getX() + 1, textLoc.getY() - 1);
        graphics.drawString((String)text, textLoc.getX() - 1, textLoc.getY() - 1);
        graphics.setColor(colour);
        graphics.drawString((String)text, textLoc.getX(), textLoc.getY());
    }

    private String formatPrice(long price, boolean shortFormat) {
        if (!shortFormat) {
            return String.format("%,d", price);
        }
        if (price >= 1000000000L) {
            double billions = (double)price / 1.0E9;
            if (Math.abs(billions - (double)Math.round(billions)) < 0.01) {
                return String.format("%.0fB", billions);
            }
            return String.format("%.2fB", billions);
        }
        if (price >= 1000000L) {
            double millions = (double)price / 1000000.0;
            if (Math.abs(millions - (double)Math.round(millions)) < 0.01) {
                return String.format("%.0fM", millions);
            }
            return String.format("%.2fM", millions);
        }
        if (price >= 1000L) {
            double thousands = (double)price / 1000.0;
            if (Math.abs(thousands - (double)Math.round(thousands)) < 0.01) {
                return String.format("%.0fK", thousands);
            }
            return String.format("%.2fK", thousands);
        }
        return Long.toString(price);
    }
}

