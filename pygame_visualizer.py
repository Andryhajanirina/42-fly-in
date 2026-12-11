"""Optional Pygame interface for animated drone simulations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from models import Drone, Zone, ZoneType
from simulation import DroneSimulation


class PygameVisualizer:
    """Display a simulation map and animate its drones turn by turn."""

    def __init__(self, width: int = 1600, height: int = 1000) -> None:
        """Configure les dimensions initiales de la fenêtre graphique.

        Args:
            width: Largeur initiale de la fenêtre, en pixels.
            height: Hauteur initiale de la fenêtre, en pixels.
        """
        self._width = width
        self._height = height
        self._panel_width = 290
        self._step_interval = 0.7
        self._animation_duration = 0.55

    def run(
        self, simulation_factory: Callable[[], DroneSimulation]
    ) -> None:
        """Ouvre l'interface Pygame et exécute sa boucle d'événements.

        Args:
            simulation_factory: Fonction qui crée une nouvelle simulation.
                Elle est rappelée lorsque l'utilisateur réinitialise la carte.

        Raises:
            RuntimeError: Si Pygame n'est pas installé dans l'environnement.
        """
        try:
            import pygame
        except ImportError as error:
            raise RuntimeError(
                "Pygame is not installed. Run 'make install-gui' first."
            ) from error

        pygame.init()
        screen = pygame.display.set_mode(
            (self._width, self._height), pygame.RESIZABLE
        )
        pygame.display.set_caption("Fly-in | Drone network simulation")
        clock = pygame.time.Clock()
        title_font = pygame.font.Font(None, 34)
        font = pygame.font.Font(None, 25)
        small_font = pygame.font.Font(None, 20)
        simulation = simulation_factory()
        playing = False
        last_step = 0.0
        animations: dict[
            int, tuple[tuple[int, int], tuple[int, int], float]
        ] = {}
        message = "Ready to simulate"

        (
            map_rect,
            panel_rect,
            play_button,
            step_button,
            reset_button,
        ) = self._layout(pygame)
        fullscreen = False
        windowed_size = (self._width, self._height)

        running = True
        while running:
            clock.tick(60)
            now = pygame.time.get_ticks() / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_F11:
                        fullscreen = not fullscreen
                        if fullscreen:
                            windowed_size = (self._width, self._height)
                            screen = pygame.display.set_mode(
                                (0, 0), pygame.FULLSCREEN
                            )
                        else:
                            screen = pygame.display.set_mode(
                                windowed_size, pygame.RESIZABLE
                            )
                        self._width, self._height = screen.get_size()
                        (
                            map_rect,
                            panel_rect,
                            play_button,
                            step_button,
                            reset_button,
                        ) = self._layout(pygame)
                        animations.clear()
                    elif event.key == pygame.K_SPACE:
                        playing = not playing and not simulation.is_complete
                    elif event.key == pygame.K_n:
                        if not simulation.is_complete and not animations:
                            self._advance_simulation(
                                simulation, map_rect, animations, now
                            )
                            message = "Advanced one turn"
                    elif event.key == pygame.K_r:
                        simulation = simulation_factory()
                        playing = False
                        animations.clear()
                        message = "Simulation reset"
                elif event.type == pygame.VIDEORESIZE and not fullscreen:
                    self._width = max(900, event.w)
                    self._height = max(650, event.h)
                    screen = pygame.display.set_mode(
                        (self._width, self._height), pygame.RESIZABLE
                    )
                    (
                        map_rect,
                        panel_rect,
                        play_button,
                        step_button,
                        reset_button,
                    ) = self._layout(pygame)
                    animations.clear()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        if play_button.collidepoint(event.pos):
                            playing = (
                                not playing and not simulation.is_complete
                            )
                            last_step = now
                        elif step_button.collidepoint(event.pos):
                            if not simulation.is_complete and not animations:
                                self._advance_simulation(
                                    simulation, map_rect, animations, now
                                )
                                message = "Advanced one turn"
                            elif animations:
                                message = "Wait for the current animation"
                        elif reset_button.collidepoint(event.pos):
                            simulation = simulation_factory()
                            playing = False
                            animations.clear()
                            message = "Simulation reset"

            self._remove_finished_animations(animations, now)
            if (
                playing
                and not animations
                and not simulation.is_complete
                and now - last_step >= self._step_interval
            ):
                self._advance_simulation(
                    simulation, map_rect, animations, now
                )
                last_step = now
                message = "All drones delivered" if (
                    simulation.is_complete
                ) else "Simulation running"
            if simulation.is_complete:
                playing = False
                if simulation.turn_count == 0:
                    message = "All drones delivered"

            screen.fill((242, 245, 249))
            self._draw_map(
                pygame, screen, simulation, map_rect, font, small_font,
                animations, now,
            )
            pygame.draw.rect(screen, (25, 35, 52), panel_rect)
            self._draw_panel(
                pygame,
                screen,
                simulation,
                title_font,
                font,
                small_font,
                play_button,
                step_button,
                reset_button,
                playing,
                message,
            )
            pygame.display.flip()

        pygame.quit()

    def _layout(self, pygame: Any) -> tuple[Any, Any, Any, Any, Any]:
        """Recalculate map, panel, and control bounds.

        Layout follows the current window dimensions.
        """
        self._panel_width = min(290, max(240, self._width // 3))
        map_rect = pygame.Rect(
            0, 0, self._width - self._panel_width, self._height
        )
        panel_rect = pygame.Rect(
            self._width - self._panel_width,
            0,
            self._panel_width,
            self._height,
        )
        play_button = pygame.Rect(panel_rect.x + 24, 250, 108, 42)
        step_button = pygame.Rect(panel_rect.x + 150, 250, 108, 42)
        reset_button = pygame.Rect(panel_rect.x + 24, 305, 234, 42)
        return (
            map_rect,
            panel_rect,
            play_button,
            step_button,
            reset_button,
        )

    def _draw_map(
        self,
        pygame: Any,
        screen: Any,
        simulation: DroneSimulation,
        area: Any,
        font: Any,
        small_font: Any,
        animations: dict[
            int, tuple[tuple[int, int], tuple[int, int], float]
        ],
        now: float,
    ) -> None:
        """Draw connections, zones, and animated drone positions."""
        draw = pygame.draw
        positions = self._positions(simulation, area)
        for connection in simulation.graph.connections:
            first = positions[connection.first]
            second = positions[connection.second]
            draw.line(screen, (154, 166, 181), first, second, 5)
            dx = second[0] - first[0]
            dy = second[1] - first[1]
            length = max(1.0, (dx * dx + dy * dy) ** 0.5)
            edge_label_offset = (
                23 if len(simulation.graph.zones) > 40 else 17
            )
            offset_x = round(-dy / length * edge_label_offset)
            offset_y = round(dx / length * edge_label_offset)
            midpoint = (
                (first[0] + second[0]) // 2 + offset_x,
                (first[1] + second[1]) // 2 + offset_y,
            )
            cost_label = small_font.render(
                str(connection.max_link_capacity), True, (55, 68, 84)
            )
            cost_rectangle = cost_label.get_rect(
                center=midpoint
            ).inflate(8, 4)
            draw.rect(
                screen, (255, 255, 255), cost_rectangle, border_radius=4
            )
            draw.rect(
                screen, (190, 199, 210), cost_rectangle, 1,
                border_radius=4,
            )
            screen.blit(cost_label, cost_label.get_rect(center=midpoint))

        node_radius = self._node_radius(simulation)
        for zone in simulation.graph.zones.values():
            position = positions[zone.name]
            color = self._zone_color(pygame, zone)
            draw.circle(screen, (255, 255, 255), position, node_radius + 4)
            draw.circle(screen, color, position, node_radius)
            draw.circle(
                screen, (42, 53, 70), position, node_radius, 2
            )
            if zone.max_drones < 999 and not zone.is_start and not zone.is_end:
                capacity = small_font.render(
                    f"C{zone.max_drones}", True, (55, 68, 84)
                )
                badge_offset = max(12, node_radius - 2)
                capacity_rectangle = capacity.get_rect(
                    center=(
                        position[0] + badge_offset,
                        position[1] - badge_offset,
                    )
                ).inflate(8, 4)
                draw.rect(
                    screen, (255, 255, 255), capacity_rectangle,
                    border_radius=5
                )
                draw.rect(
                    screen, (190, 199, 210), capacity_rectangle, 1,
                    border_radius=5
                )
                capacity_text_rectangle = capacity.get_rect(
                    center=capacity_rectangle.center
                )
                screen.blit(capacity, capacity_text_rectangle)

        label_size = 15 if len(simulation.graph.zones) > 40 else 18
        label_font = pygame.font.Font(None, label_size)
        label_rectangles = self._zone_label_rectangles(
            pygame, simulation, positions, area, label_font
        )
        for zone_name, rectangle in label_rectangles.items():
            display_name = self._display_zone_name(zone_name)
            lines = self._zone_label_lines(display_name, label_font)
            draw.rect(screen, (242, 245, 249), rectangle, border_radius=4)
            draw.rect(screen, (205, 213, 224), rectangle, 1, border_radius=4)
            for line_index, line_text in enumerate(lines):
                label = label_font.render(line_text, True, (35, 45, 60))
                screen.blit(
                    label,
                    (
                        rectangle.x + 5,
                        rectangle.y + 2
                        + line_index * label_font.get_linesize(),
                    ),
                )

        for drone in simulation.drones:
            position = self._animated_position(
                drone, simulation, positions, animations, now
            )
            self._draw_drone_icon(pygame, screen, position, drone.drone_id)

        self._draw_map_legend(pygame, screen, simulation, area)

    def _zone_label_rectangles(
        self,
        pygame: Any,
        simulation: DroneSimulation,
        positions: dict[str, tuple[int, int]],
        area: Any,
        font: Any,
    ) -> dict[str, Any]:
        """Place zone labels without overlapping nearby labels or nodes."""
        zones = simulation.graph.zones
        node_radius = self._node_radius(simulation)
        obstacle_size = node_radius * 2 + 10
        node_obstacles = {
            name: pygame.Rect(
                position[0] - obstacle_size // 2,
                position[1] - obstacle_size // 2,
                obstacle_size,
                obstacle_size,
            )
            for name, position in positions.items()
        }
        obstacles = list(node_obstacles.values())

        for zone in zones.values():
            if zone.max_drones >= 999 or zone.is_start or zone.is_end:
                continue
            position = positions[zone.name]
            capacity = font.render(
                f"C{zone.max_drones}", True, (55, 68, 84)
            )
            obstacles.append(
                pygame.Rect(
                    position[0] + max(14, node_radius - 3)
                    - capacity.get_width() // 2 - 4,
                    position[1] - max(14, node_radius - 3)
                    - capacity.get_height() // 2 - 2,
                    capacity.get_width() + 8,
                    capacity.get_height() + 4,
                )
            )

        ordered_names = sorted(
            zones,
            key=lambda name: (
                -len(simulation.graph.neighbors(name)),
                name,
            ),
        )
        placed: dict[str, Any] = {}
        label_obstacles: list[Any] = []

        for name in ordered_names:
            position = positions[name]
            display_name = self._display_zone_name(name)
            lines = self._zone_label_lines(display_name, font)
            width = max(font.size(line)[0] for line in lines) + 10
            height = font.get_linesize() * len(lines) + 4
            center_x, center_y = position
            label_offset = node_radius + 10
            candidates = [
                (center_x - width // 2, center_y + label_offset),
                (
                    center_x - width // 2,
                    center_y - height - label_offset,
                ),
                (center_x + label_offset, center_y - height // 2),
                (
                    center_x - width - label_offset,
                    center_y - height // 2,
                ),
                (
                    center_x + label_offset,
                    center_y + label_offset,
                ),
                (
                    center_x - width - label_offset,
                    center_y + label_offset,
                ),
                (
                    center_x + label_offset,
                    center_y - height - label_offset,
                ),
                (
                    center_x - width - label_offset,
                    center_y - height - label_offset,
                ),
            ]

            best_rectangle = None
            best_score = float("inf")
            for candidate_x, candidate_y in candidates:
                raw_rectangle = pygame.Rect(
                    candidate_x, candidate_y, width, height
                )
                rectangle = raw_rectangle.clamp(area)
                score = (
                    abs(raw_rectangle.x - rectangle.x)
                    + abs(raw_rectangle.y - rectangle.y)
                ) * 1000
                for obstacle in obstacles:
                    if obstacle is node_obstacles[name]:
                        continue
                    intersection = rectangle.clip(obstacle)
                    score += intersection.width * intersection.height * 5
                for other in label_obstacles:
                    intersection = rectangle.clip(other)
                    score += intersection.width * intersection.height * 3
                if score < best_score:
                    best_score = score
                    best_rectangle = rectangle
                if score == 0:
                    break

            if best_rectangle is not None:
                placed[name] = best_rectangle
                label_obstacles.append(best_rectangle)

        return placed

    def _node_radius(self, simulation: DroneSimulation) -> int:
        """Reduce node size on dense maps to preserve visible separation."""
        return 14 if len(simulation.graph.zones) > 40 else 25

    def _display_zone_name(self, name: str) -> str:
        """Show the complete zone name without changing its identifier."""
        return name.replace("_", " ").lower()

    def _zone_label_lines(self, name: str, font: Any) -> list[str]:
        """Wrap long zone names into readable lines."""
        words = name.split()
        lines: list[str] = []
        current = ""
        max_width = 110
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines or [name]

    def _draw_drone_icon(
        self,
        pygame: Any,
        screen: Any,
        position: tuple[int, int],
        drone_id: int | None = None,
    ) -> None:
        """Draw a small top-down drone with four propellers."""
        center_x, center_y = position
        arm_color = (20, 66, 112)
        propeller_color = (220, 235, 247)
        body_color = (24, 105, 190)
        propeller_offsets = (
            (-8, -8),
            (8, -8),
            (-8, 8),
            (8, 8),
        )
        for offset_x, offset_y in propeller_offsets:
            propeller = (
                center_x + offset_x,
                center_y + offset_y,
            )
            pygame.draw.line(
                screen, arm_color, position, propeller, 3
            )
            pygame.draw.circle(
                screen, (255, 255, 255), propeller, 4
            )
            pygame.draw.circle(
                screen, propeller_color, propeller, 3
            )
        pygame.draw.circle(screen, arm_color, position, 6)
        pygame.draw.circle(screen, body_color, position, 5)
        if drone_id is not None:
            font = pygame.font.Font(None, 12)
            label = font.render(str(drone_id), True, (255, 255, 255))
            screen.blit(
                label,
                (
                    center_x - label.get_width() // 2,
                    center_y - label.get_height() // 2,
                ),
            )

    def _draw_map_legend(
        self,
        pygame: Any,
        screen: Any,
        simulation: DroneSimulation,
        area: Any,
    ) -> None:
        """Draw a wrapped legend with every distinct zone color."""
        entries = self._legend_entries(pygame, simulation)
        entries.append(((24, 105, 190), "Drone"))
        legend_font = pygame.font.Font(None, 20)
        item_gap = 14
        row_height = 29
        max_width = area.width - 24
        rows: list[list[tuple[tuple[int, int, int], str, int]]] = [[]]
        row_width = 0

        for color, label in entries:
            item_width = 28 + legend_font.size(label)[0]
            required_width = item_width + (item_gap if rows[-1] else 0)
            if row_width + required_width > max_width and rows[-1]:
                rows.append([])
                row_width = 0
                required_width = item_width
            rows[-1].append((color, label, item_width))
            row_width += required_width

        total_height = len(rows) * row_height + 12
        background = pygame.Rect(
            area.x + 12,
            area.bottom - total_height - 10,
            area.width - 24,
            total_height,
        )
        pygame.draw.rect(
            screen, (25, 35, 52), background, border_radius=8
        )

        for row_index, row in enumerate(rows):
            current_x = background.x + 14
            item_y = background.y + 7 + row_index * row_height
            for color, label, item_width in row:
                if label == "Drone":
                    self._draw_drone_icon(
                        pygame, screen, (current_x + 7, item_y + 8)
                    )
                else:
                    pygame.draw.circle(
                        screen, color, (current_x + 7, item_y + 8), 7
                    )
                self._panel_text(
                    screen, legend_font, label, current_x + 20, item_y,
                    (245, 248, 252)
                )
                current_x += item_width + item_gap

    def _positions(
        self, simulation: DroneSimulation, area: Any
    ) -> dict[str, tuple[int, int]]:
        """Scale map coordinates into the available drawing area."""
        zones = simulation.graph.zones
        xs = [zone.x for zone in zones.values()]
        ys = [zone.y for zone in zones.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        padding = 45 if len(zones) > 40 else 90
        usable_width = max(1, area.width - 2 * padding)
        usable_height = max(1, area.height - 2 * padding)
        span_x = max(1, max_x - min_x)
        span_y = max(1, max_y - min_y)
        scale = min(usable_width / span_x, usable_height / span_y)
        offset_x = (area.width - (max_x - min_x) * scale) / 2
        offset_y = (area.height - (max_y - min_y) * scale) / 2
        return {
            name: (
                int(offset_x + (zone.x - min_x) * scale),
                int(offset_y + (zone.y - min_y) * scale),
            )
            for name, zone in zones.items()
        }

    def _advance_simulation(
        self,
        simulation: DroneSimulation,
        area: Any,
        animations: dict[
            int, tuple[tuple[int, int], tuple[int, int], float]
        ],
        now: float,
    ) -> None:
        """Advance one logical turn and record visual movement paths."""
        positions = self._positions(simulation, area)
        starts = {
            drone.drone_id: self._drone_position(
                drone, simulation, positions
            )
            for drone in simulation.drones
        }
        simulation.step()
        for drone in simulation.drones:
            start = starts[drone.drone_id]
            if (
                drone.transit_connection is not None
                and drone.transit_destination is not None
            ):
                connection = next(
                    (
                        item for item in simulation.graph.connections
                        if item.name == drone.transit_connection
                    ),
                    None,
                )
                if connection is None:
                    continue
                first = positions[connection.first]
                second = positions[connection.second]
                end = (
                    (first[0] + second[0]) // 2,
                    (first[1] + second[1]) // 2,
                )
            else:
                end = positions[drone.current_zone]
            if start != end:
                animations[drone.drone_id] = (start, end, now)

    def _remove_finished_animations(
        self,
        animations: dict[
            int, tuple[tuple[int, int], tuple[int, int], float]
        ],
        now: float,
    ) -> None:
        """Remove animations that have reached their destination."""
        finished = [
            drone_id
            for drone_id, (_, _, started) in animations.items()
            if now - started >= self._animation_duration
        ]
        for drone_id in finished:
            del animations[drone_id]

    def _animated_position(
        self,
        drone: Drone,
        simulation: DroneSimulation,
        positions: dict[str, tuple[int, int]],
        animations: dict[
            int, tuple[tuple[int, int], tuple[int, int], float]
        ],
        now: float,
    ) -> tuple[int, int]:
        """Interpolate a drone position between two map coordinates."""
        animation = animations.get(drone.drone_id)
        if animation is None:
            return self._drone_position(drone, simulation, positions)
        start, end, started = animation
        progress = min(
            1.0, max(0.0, (now - started) / self._animation_duration)
        )
        return (
            round(start[0] + (end[0] - start[0]) * progress),
            round(start[1] + (end[1] - start[1]) * progress),
        )

    def _drone_position(
        self,
        drone: Drone,
        simulation: DroneSimulation,
        positions: dict[str, tuple[int, int]],
    ) -> tuple[int, int]:
        """Place a drone on its zone or midway through a restricted link."""
        if drone.transit_connection is None:
            return positions[drone.current_zone]
        for connection in simulation.graph.connections:
            if connection.name == drone.transit_connection:
                first = positions[connection.first]
                second = positions[connection.second]
                return (
                    (first[0] + second[0]) // 2,
                    (first[1] + second[1]) // 2,
                )
        return positions[drone.current_zone]

    def _zone_color(self, pygame: Any, zone: Zone) -> tuple[int, int, int]:
        """Resolve a map color or use a semantic zone-type color."""
        defaults = {
            ZoneType.NORMAL: (117, 177, 219),
            ZoneType.BLOCKED: (82, 88, 98),
            ZoneType.RESTRICTED: (239, 173, 71),
            ZoneType.PRIORITY: (92, 178, 125),
        }
        if zone.color is None:
            return defaults[zone.zone_type]
        try:
            color = pygame.Color(zone.color)
            return color.r, color.g, color.b
        except ValueError:
            return defaults[zone.zone_type]

    def _draw_panel(
        self,
        pygame: Any,
        screen: Any,
        simulation: DroneSimulation,
        title_font: Any,
        font: Any,
        small_font: Any,
        play_button: Any,
        step_button: Any,
        reset_button: Any,
        playing: bool,
        message: str,
    ) -> None:
        """Draw simulation status, controls, and keyboard shortcuts."""
        panel_x = self._width - self._panel_width
        title = title_font.render("FLY-IN", True, (255, 255, 255))
        screen.blit(title, (panel_x + 24, 35))
        subtitle = small_font.render(
            "DRONE NETWORK SIMULATOR", True, (170, 187, 207)
        )
        screen.blit(subtitle, (panel_x + 25, 70))

        self._panel_text(
            screen, font, "Simulation", panel_x + 24, 125, (255, 255, 255)
        )
        self._panel_text(
            screen,
            title_font,
            f"Turn {simulation.turn_count}",
            panel_x + 24,
            157,
            (255, 207, 92),
        )
        delivered = sum(drone.delivered for drone in simulation.drones)
        self._panel_text(
            screen,
            font,
            f"Drones delivered: {delivered}/{len(simulation.drones)}",
            panel_x + 24,
            205,
            (225, 233, 243),
        )

        self._button(
            pygame, screen, play_button,
            "Pause" if playing else "Play", (49, 132, 105)
        )
        self._button(pygame, screen, step_button, "Step", (57, 105, 160))
        self._button(
            pygame, screen, reset_button, "Reset simulation",
            (91, 101, 119)
        )

        status_color = (
            (112, 211, 157)
            if simulation.is_complete
            else (190, 204, 222)
        )
        self._panel_text(
            screen, font, "Status", panel_x + 24, 385, (255, 255, 255)
        )
        self._panel_text(
            screen, small_font, message, panel_x + 24, 415, status_color
        )
        self._panel_text(
            screen, small_font, "SPACE: play/pause   N: step", panel_x + 24,
            self._height - 70, (170, 187, 207)
        )
        self._panel_text(
            screen, small_font, "R: reset   ESC: quit", panel_x + 24,
            self._height - 42, (170, 187, 207)
        )

    def _legend_entries(
        self, pygame: Any, simulation: DroneSimulation
    ) -> list[tuple[tuple[int, int, int], str]]:
        """Build legend entries from actual zone types and display colors."""
        entries: list[tuple[tuple[int, int, int], str]] = []
        seen: set[tuple[ZoneType, str | None]] = set()
        for zone in simulation.graph.zones.values():
            key = (zone.zone_type, zone.color)
            if key in seen:
                continue
            seen.add(key)
            type_label = {
                ZoneType.NORMAL: "Normal",
                ZoneType.BLOCKED: "Blocked",
                ZoneType.RESTRICTED: "Restricted",
                ZoneType.PRIORITY: "Priority",
            }[zone.zone_type]
            label = (
                type_label
                if zone.color is None
                else f"{type_label} ({zone.color})"
            )
            entries.append((self._zone_color(pygame, zone), label))
        return entries

    def _button(
        self,
        pygame: Any,
        screen: Any,
        rectangle: Any,
        label: str,
        color: tuple[int, int, int],
    ) -> None:
        """Draw one rounded control button."""
        pygame.draw.rect(screen, color, rectangle, border_radius=8)
        font = pygame.font.Font(None, 23)
        text = font.render(label, True, (255, 255, 255))
        screen.blit(
            text,
            (
                rectangle.centerx - text.get_width() // 2,
                rectangle.centery - text.get_height() // 2,
            ),
        )

    def _panel_text(
        self,
        screen: Any,
        font: Any,
        label: str,
        x: int,
        y: int,
        color: tuple[int, int, int],
    ) -> None:
        """Draw a line of panel text."""
        screen.blit(font.render(label, True, color), (x, y))
