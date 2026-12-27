from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import pygame


MAX_TOWER_LEVEL = 3
SELL_REFUND_RATIO = 0.70

LEVEL_DAMAGE_MULT = {1: 1.0, 2: 1.45, 3: 2.05}
LEVEL_RANGE_MULT = {1: 1.0, 2: 1.12, 3: 1.25}
LEVEL_UPGRADE_COST_MULT = {1: 0.75, 2: 1.15}


@dataclass
class TowerSpec:
    key: str
    name: str
    cost: int
    damage: float
    range_units: float
    fire_interval: float
    color: Tuple[int, int, int]


@dataclass
class Tower:
    slot_id: int
    spec: TowerSpec
    level: int = 1
    total_cost: int = 0
    cooldown: float = 0.0
    flash_timer: float = 0.0

    def damage(self) -> float:
        return self.spec.damage * LEVEL_DAMAGE_MULT[self.level]

    def range_units(self) -> float:
        return self.spec.range_units * LEVEL_RANGE_MULT[self.level]

    def fire_interval(self) -> float:
        return self.spec.fire_interval / (1.0 + 0.10 * (self.level - 1))

    def upgrade_cost(self) -> Optional[int]:
        if self.level >= MAX_TOWER_LEVEL:
            return None
        return int(self.spec.cost * LEVEL_UPGRADE_COST_MULT[self.level])


@dataclass
class Enemy:
    enemy_id: int
    kind: str
    hp: float
    max_hp: float
    speed: float
    reward: int
    armor: float = 0.0
    progress: float = 0.0


@dataclass
class SpawnEntry:
    kind: str
    count: int
    interval: float
    spawned: int = 0
    timer: float = 0.0


@dataclass
class BeamFx:
    start: Tuple[int, int]
    end: Tuple[int, int]
    color: Tuple[int, int, int]
    ttl: float = 0.12


@dataclass
class GameState:
    gold: int = 120
    lives: int = 10
    wave: int = 0
    phase: str = "prep"
    action_mode: str = "build"
    prep_timer: float = 4.0
    towers: Dict[int, Tower] = field(default_factory=dict)
    enemies: List[Enemy] = field(default_factory=list)
    queue: List[SpawnEntry] = field(default_factory=list)
    beams: List[BeamFx] = field(default_factory=list)
    next_enemy_id: int = 1
    selected_tower_key: str = "archer"
    status_msg: str = "Kule sec ve slota dokun"
    touch_guard_timer: float = 0.0


TOWER_SPECS: Dict[str, TowerSpec] = {
    "archer": TowerSpec("archer", "Okcu", 40, 20.0, 3.2, 0.65, (72, 199, 142)),
    "cannon": TowerSpec("cannon", "Top", 75, 48.0, 2.5, 1.45, (245, 158, 11)),
}

ENEMY_BASE = {
    "runner": {"hp": 45.0, "speed": 0.13, "reward": 14, "armor": 0.0, "color": (239, 68, 68)},
    "tank": {"hp": 135.0, "speed": 0.065, "reward": 28, "armor": 0.25, "color": (139, 92, 246)},
}

SLOT_PROGRESS: Dict[int, float] = {
    1: 0.22,
    2: 0.46,
    3: 0.68,
    4: 0.86,
}


def build_wave_queue(wave_no: int) -> List[SpawnEntry]:
    return [
        SpawnEntry("runner", count=5 + wave_no * 2, interval=0.85),
        SpawnEntry("tank", count=max(1, wave_no // 2), interval=2.1),
    ]


def start_next_wave(state: GameState) -> None:
    if state.phase in ("combat", "gameover"):
        return
    state.wave += 1
    state.queue = build_wave_queue(state.wave)
    state.phase = "combat"
    state.status_msg = f"Dalga {state.wave} basladi!"


def interact_with_slot(state: GameState, slot_id: int) -> None:
    if state.phase == "gameover":
        return

    tower = state.towers.get(slot_id)

    if state.action_mode == "sell":
        if not tower:
            state.status_msg = "Bu slot bos"
            return
        sold = state.towers.pop(slot_id)
        refund = int(sold.total_cost * SELL_REFUND_RATIO)
        state.gold += refund
        state.status_msg = f"{sold.spec.name} Lv.{sold.level} satildi (+{refund}g)"
        return

    if state.action_mode == "upgrade":
        if not tower:
            state.status_msg = "Yukseltmek icin dolu slot sec"
            return
        cost = tower.upgrade_cost()
        if cost is None:
            state.status_msg = "Maksimum seviye (Lv.3)"
            return
        if state.gold < cost:
            state.status_msg = f"Yukseltme icin {cost}g gerekli"
            return
        state.gold -= cost
        tower.level += 1
        tower.total_cost += cost
        state.status_msg = f"{tower.spec.name} Lv.{tower.level} oldu!"
        return

    if tower:
        state.status_msg = f"Slot dolu (Lv.{tower.level}) - Yukselt/Sat sec"
        return

    spec = TOWER_SPECS[state.selected_tower_key]
    if state.gold < spec.cost:
        state.status_msg = "Yetersiz altin"
        return

    state.gold -= spec.cost
    state.towers[slot_id] = Tower(
        slot_id=slot_id,
        spec=spec,
        level=1,
        total_cost=spec.cost,
    )
    state.status_msg = f"{spec.name} Lv.1 kuruldu"


def get_layout(w: int, h: int):
    hud_h = int(h * 0.11)
    panel_h = int(h * 0.21)
    play_top = hud_h + 16
    play_bottom = h - panel_h - 16

    road_x = int(w * 0.56)
    slot_x = int(w * 0.24)
    slot_radius = max(24, int(min(w, h) * 0.055))

    slot_rects: Dict[int, pygame.Rect] = {}
    for slot_id, prog in SLOT_PROGRESS.items():
        cy = int(play_top + prog * (play_bottom - play_top))
        slot_rects[slot_id] = pygame.Rect(
            slot_x - slot_radius,
            cy - slot_radius,
            slot_radius * 2,
            slot_radius * 2,
        )

    panel_top = h - panel_h
    gap = 12
    row_h = (panel_h - gap * 3) // 2
    row1_y = panel_top + gap
    row2_y = row1_y + row_h + gap

    w2 = (w - gap * 3) // 2
    w3 = (w - gap * 4) // 3

    buttons = {
        "archer": pygame.Rect(gap, row1_y, w2, row_h),
        "cannon": pygame.Rect(gap * 2 + w2, row1_y, w2, row_h),
        "upgrade": pygame.Rect(gap, row2_y, w3, row_h),
        "sell": pygame.Rect(gap * 2 + w3, row2_y, w3, row_h),
        "start_wave": pygame.Rect(gap * 3 + w3 * 2, row2_y, w3, row_h),
    }

    return hud_h, panel_h, play_top, play_bottom, road_x, slot_rects, buttons


def enemy_pos(prog: float, road_x: int, play_top: int, play_bottom: int) -> Tuple[int, int]:
    y = int(play_top + max(0.0, min(1.0, prog)) * (play_bottom - play_top))
    return road_x, y


def update_game(state: GameState, dt: float, w: int, h: int) -> None:
    state.touch_guard_timer = max(0.0, state.touch_guard_timer - dt)
    state.beams = [b for b in state.beams if (b.ttl := b.ttl - dt) > 0]
    for tower in state.towers.values():
        tower.flash_timer = max(0.0, tower.flash_timer - dt)

    if state.phase == "gameover":
        return

    _, _, play_top, play_bottom, road_x, slot_rects, _ = get_layout(w, h)

    if state.phase == "prep":
        state.prep_timer -= dt
        if state.prep_timer <= 0:
            start_next_wave(state)
        return

    active = next((e for e in state.queue if e.spawned < e.count), None)
    if active:
        active.timer -= dt
        if active.timer <= 0:
            base = ENEMY_BASE[active.kind]
            scale = 1.0 + (state.wave - 1) * 0.22
            hp = base["hp"] * scale
            state.enemies.append(
                Enemy(
                    enemy_id=state.next_enemy_id,
                    kind=active.kind,
                    hp=hp,
                    max_hp=hp,
                    speed=base["speed"],
                    reward=base["reward"],
                    armor=base["armor"],
                )
            )
            state.next_enemy_id += 1
            active.spawned += 1
            active.timer = active.interval

    survivors: List[Enemy] = []
    for enemy in state.enemies:
        enemy.progress += enemy.speed * dt
        if enemy.progress >= 1.0:
            state.lives -= 1
            state.status_msg = "Bir dusman usse girdi!"
            if state.lives <= 0:
                state.lives = 0
                state.phase = "gameover"
                state.status_msg = "Oyun bitti - Yeniden baslatmak icin dokun"
                return
        else:
            survivors.append(enemy)
    state.enemies = survivors

    for slot_id, tower in state.towers.items():
        tower.cooldown = max(0.0, tower.cooldown - dt)
        if tower.cooldown > 0 or not state.enemies:
            continue

        slot_prog = SLOT_PROGRESS[slot_id]
        in_range = [
            e for e in state.enemies
            if abs(e.progress - slot_prog) * 10.0 <= tower.range_units()
        ]
        if not in_range:
            continue

        target = max(in_range, key=lambda e: e.progress)
        dmg = tower.damage() * (1.0 - target.armor)
        target.hp -= dmg
        tower.cooldown = tower.fire_interval()
        tower.flash_timer = 0.10

        rect = slot_rects[slot_id]
        ex, ey = enemy_pos(target.progress, road_x, play_top, play_bottom)
        state.beams.append(BeamFx(rect.center, (ex, ey), tower.spec.color, ttl=0.12))

    alive: List[Enemy] = []
    for enemy in state.enemies:
        if enemy.hp <= 0:
            state.gold += enemy.reward
        else:
            alive.append(enemy)
    state.enemies = alive

    if all(e.spawned >= e.count for e in state.queue) and not state.enemies:
        bonus = 20 + state.wave * 5
        state.gold += bonus
        state.phase = "prep"
        state.prep_timer = 5.0
        state.status_msg = f"Dalga {state.wave} temizlendi (+{bonus}g)"


def handle_tap(state: GameState, pos: Tuple[int, int], w: int, h: int) -> None:
    if state.phase == "gameover":
        fresh = GameState(selected_tower_key=state.selected_tower_key)
        state.__dict__.update(fresh.__dict__)
        return

    _, _, _, _, _, slot_rects, buttons = get_layout(w, h)

    if buttons["archer"].collidepoint(pos):
        state.selected_tower_key = "archer"
        state.action_mode = "build"
        state.status_msg = "Kur modu: Okcu (40g)"
        return
    if buttons["cannon"].collidepoint(pos):
        state.selected_tower_key = "cannon"
        state.action_mode = "build"
        state.status_msg = "Kur modu: Top (75g)"
        return
    if buttons["upgrade"].collidepoint(pos):
        state.action_mode = "upgrade"
        state.status_msg = "Yukselt modu aktif - kuleye dokun"
        return
    if buttons["sell"].collidepoint(pos):
        state.action_mode = "sell"
        state.status_msg = "Sat modu aktif - %70 iade"
        return
    if buttons["start_wave"].collidepoint(pos):
        start_next_wave(state)
        return

    for slot_id, rect in slot_rects.items():
        if rect.inflate(18, 18).collidepoint(pos):
            interact_with_slot(state, slot_id)
            return


def draw_button(
    screen: pygame.Surface,
    rect: pygame.Rect,
    title: str,
    subtitle: str,
    bg: Tuple[int, int, int],
    border: Tuple[int, int, int],
    small: pygame.font.Font,
    sub_color: Tuple[int, int, int] = (250, 204, 21),
    active: bool = False,
) -> None:
    pygame.draw.rect(screen, bg, rect, border_radius=10)
    pygame.draw.rect(screen, border, rect, width=3 if active else 1, border_radius=10)
    t1 = small.render(title, True, (248, 250, 252))
    t2 = small.render(subtitle, True, sub_color)
    screen.blit(t1, t1.get_rect(center=(rect.centerx, rect.centery - 11)))
    screen.blit(t2, t2.get_rect(center=(rect.centerx, rect.centery + 12)))


def draw_game(
    screen: pygame.Surface,
    state: GameState,
    font: pygame.font.Font,
    small: pygame.font.Font,
) -> None:
    w, h = screen.get_size()
    hud_h, panel_h, play_top, play_bottom, road_x, slot_rects, buttons = get_layout(w, h)

    screen.fill((18, 22, 30))

    pygame.draw.rect(screen, (30, 37, 50), (0, 0, w, hud_h))
    hud_text = f"Can: {state.lives}   Altin: {state.gold}   Dalga: {state.wave}"
    screen.blit(font.render(hud_text, True, (241, 245, 249)), (16, 14))
    phase_info = f"Hazirlik: {state.prep_timer:.1f}s" if state.phase == "prep" else state.phase.upper()
    screen.blit(
        small.render(f"{phase_info} | {state.status_msg}", True, (148, 163, 184)),
        (16, hud_h - 28),
    )

    pygame.draw.line(screen, (71, 85, 105), (road_x, play_top), (road_x, play_bottom), 26)
    pygame.draw.circle(screen, (34, 197, 94), (road_x, play_top), 14)
    pygame.draw.circle(screen, (239, 68, 68), (road_x, play_bottom), 16)

    for slot_id, rect in slot_rects.items():
        tower = state.towers.get(slot_id)
        if tower:
            color = (255, 255, 255) if tower.flash_timer > 0 else tower.spec.color
            pygame.draw.circle(screen, color, rect.center, rect.width // 2)
            ring_color = (250, 204, 21) if state.action_mode == "upgrade" and tower.level < MAX_TOWER_LEVEL else (
                (248, 113, 113) if state.action_mode == "sell" else (15, 23, 42)
            )
            pygame.draw.circle(screen, ring_color, rect.center, rect.width // 2, 3)
            label = small.render(f"{tower.spec.name[0]} L{tower.level}", True, (15, 23, 42))
            screen.blit(label, label.get_rect(center=rect.center))
        else:
            border_c = (74, 222, 128) if state.action_mode == "build" else (45, 55, 72)
            pygame.draw.circle(screen, border_c, rect.center, rect.width // 2, 3)
            label = small.render(f"S{slot_id}", True, (148, 163, 184))
            screen.blit(label, label.get_rect(center=rect.center))

    for enemy in state.enemies:
        ex, ey = enemy_pos(enemy.progress, road_x, play_top, play_bottom)
        radius = 18 if enemy.kind == "tank" else 13
        color = ENEMY_BASE[enemy.kind]["color"]
        pygame.draw.circle(screen, color, (ex, ey), radius)

        bar_w = radius * 2
        ratio = max(0.0, enemy.hp / enemy.max_hp)
        pygame.draw.rect(screen, (15, 23, 42), (ex - radius, ey - radius - 10, bar_w, 6))
        pygame.draw.rect(screen, (74, 222, 128), (ex - radius, ey - radius - 10, int(bar_w * ratio), 6))

    for beam in state.beams:
        pygame.draw.line(screen, beam.color, beam.start, beam.end, 3)

    pygame.draw.rect(screen, (25, 31, 43), (0, h - panel_h, w, panel_h))

    for key in ("archer", "cannon"):
        spec = TOWER_SPECS[key]
        active = state.action_mode == "build" and state.selected_tower_key == key
        draw_button(
            screen,
            buttons[key],
            spec.name,
            f"{spec.cost}g",
            (39, 49, 66),
            (255, 255, 255) if active else (71, 85, 105),
            small,
            active=active,
        )

    upg_active = state.action_mode == "upgrade"
    draw_button(
        screen,
        buttons["upgrade"],
        "Yukselt",
        "Max Lv.3",
        (51, 65, 85),
        (250, 204, 21) if upg_active else (71, 85, 105),
        small,
        sub_color=(254, 240, 138),
        active=upg_active,
    )

    sell_active = state.action_mode == "sell"
    draw_button(
        screen,
        buttons["sell"],
        "Sat",
        "%70 iade",
        (69, 39, 45),
        (248, 113, 113) if sell_active else (100, 55, 65),
        small,
        sub_color=(254, 202, 202),
        active=sell_active,
    )

    wave_active = state.phase == "prep"
    draw_button(
        screen,
        buttons["start_wave"],
        "Dalga Baslat",
        f"#{state.wave + 1}" if wave_active else "Savas",
        (37, 99, 235) if wave_active else (30, 41, 59),
        (147, 197, 253) if wave_active else (71, 85, 105),
        small,
        sub_color=(219, 234, 254),
        active=wave_active,
    )


def main() -> None:
    pygame.init()
    info = pygame.display.Info()
    w = info.current_w if info.current_w > 0 else 540
    h = info.current_h if info.current_h > 0 else 960
    if w > h:
        w, h = 540, 960

    screen = pygame.display.set_mode((w, h))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, max(24, int(h * 0.03)))
    small = pygame.font.SysFont(None, max(19, int(h * 0.022)))

    state = GameState()
    running = True

    while running:
        raw_dt = clock.tick(60) / 1000.0
        dt = min(raw_dt, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.FINGERDOWN:
                px = int(event.x * w)
                py = int(event.y * h)
                state.touch_guard_timer = 0.15
                handle_tap(state, (px, py), w, h)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state.touch_guard_timer <= 0.0:
                    handle_tap(state, event.pos, w, h)

        update_game(state, dt, w, h)
        draw_game(screen, state, font, small)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
