
package com.diggosplugins;

import java.awt.Color;
import java.awt.Dimension;
import java.awt.Graphics2D;
import java.awt.Shape;
import javax.inject.Inject;
import net.runelite.api.Client;
import net.runelite.api.Player;
import net.runelite.api.Point;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayLayer;
import net.runelite.client.ui.overlay.OverlayPosition;
import net.runelite.client.ui.overlay.OverlayUtil;

public class NameChangerOverlay
extends Overlay {
    private final Client client;
    private final NameChangerPlugin plugin;
    private final NameChangerConfig config;

    @Inject
    private NameChangerOverlay(Client client, NameChangerPlugin plugin, NameChangerConfig config) {
        this.client = client;
        this.plugin = plugin;
        this.config = config;
        this.setPosition(OverlayPosition.DYNAMIC);
        this.setLayer(OverlayLayer.ABOVE_SCENE);
    }

    public Dimension render(Graphics2D graphics) {
        for (Player player : this.client.getTopLevelWorldView().players()) {
            Point textLocation;
            Shape hull;
            String displayName;
            String customName;
            Color color;
            if (player == null || player.getName() == null || (color = (customName = this.plugin.getCustomName(player)) != null ? this.config.customNameColor() : this.plugin.getIndicatorColor(player)) == null) continue;
            String string = displayName = customName != null ? customName : player.getName();
            if (this.config.highlightOutline() && (hull = player.getConvexHull()) != null) {
                OverlayUtil.renderPolygon((Graphics2D)graphics, (Shape)hull, (Color)color);
            }
            if ((textLocation = player.getCanvasTextLocation(graphics, displayName, player.getLogicalHeight() + 40)) == null) continue;
            OverlayUtil.renderTextLocation((Graphics2D)graphics, (Point)textLocation, (String)displayName, (Color)color);
        }
        return null;
    }
}

