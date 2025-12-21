import sys
from time import sleep

import pygame
import pickle # для сохранения игры
import random

from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from ship import Ship
from bullet import Bullet
from alien import Alien
from bonus import Bonus

class AlienInvasion:
    """Overall class to manage game assets and behavior."""

    def __init__(self):
        """Initialize the game, and create game resources."""
        pygame.init()
        self.settings = Settings()

        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.settings.screen_width = self.screen.get_rect().width
        self.settings.screen_height = self.screen.get_rect().height
        pygame.display.set_caption("Alien Invasion")

        self.stats = GameStats(self)
        self.sb = Scoreboard(self)

        self.ship = Ship(self)
        self.bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()
        self.bonuses = pygame.sprite.Group()

        self._create_fleet()

        # Создание кнопки play
        self.play_button = Button(self, "Play")

        # Добавление звуков
        self.sound_shoot = pygame.mixer.Sound("sound_effects/blaster_shot.mp3")
        self.sound_hit = pygame.mixer.Sound("sound_effects/hit.mp3")
        self.sound_heart = pygame.mixer.Sound("sound_effects/minus_heart.mp3")
        self.sound_gameover = pygame.mixer.Sound("sound_effects/gameover.mp3")

        self.sound_bonus = pygame.mixer.Sound("sound_effects/bonus.mp3")
        self.sound_power = pygame.mixer.Sound("sound_effects/power_up.mp3")

        # Имя файла для сохранения
        self.save_filename = "savegame.pkl"


    def run_game(self):
        """Start the main loop for the game."""
        while True:
            self._check_events()

            if self.stats.game_active:
                self.ship.update()
                self.bullets.update()
                self._update_bullets()
                self._update_aliens()
                self.bonuses.update()
                self._check_bonus_collision()

                # Обновление таймера усиленных снарядов
                if self.settings.bullet_power_active:
                    self.settings.bullet_power_time -= 1
                    if self.settings.bullet_power_time <= 0:
                        self.settings.bullet_power_active = False

                        for bullet in self.bullets:
                            bullet.color = self.settings.bullet_color
                            bullet.rect.width = self.settings.bullet_width
                            bullet.rect.height = self.settings.bullet_height
                            bullet.is_powered = False

            self._update_screen()

    def _check_events(self):
        """Respond to keypresses and mouse events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                self._check_keydown_events(event)
            elif event.type == pygame.KEYUP:
                self._check_keyup_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                self._check_play_button(mouse_pos)

    def _check_play_button(self, mouse_pos):
        """Запускает новую игру при нажатии кнопки Play"""
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.stats.game_active:
            # Сброс игровых настроек.
            self.settings.initialize_dynamic_settings()
    
            # Сброс игровой статистики.
            self.stats.reset_stats()
            self.stats.game_active = True
            self.sb.prep_score()
            self.sb.prep_level()
            self.sb.prep_ships()

            # Очистка списков пришельцев и снарядов
            self.aliens.empty()
            self.bullets.empty()

            # Создание нового флота и размещение корабля в центре
            self._create_fleet()
            self.ship.center_ship()

            # Указатель мыши скрывается.
            pygame.mouse.set_visible(False)

    def _check_keydown_events(self, event):
        """Respond to keypresses."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = True
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = True
        elif event.key == pygame.K_q:
            sys.exit()
        elif event.key == pygame.K_SPACE:
            self._fire_bullet()

        elif event.key == pygame.K_s:  
            self.save_game()           
        elif event.key == pygame.K_l:  
            self.load_game() 

    def _check_keyup_events(self, event):
        """Respond to key releases."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = False
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = False

    def _fire_bullet(self):
        """Создание нового снаряда и включение его в группу bullets."""
        # if len(self.bullets) < self.settings.bullets_allowed:
        #     new_bullet = Bullet(self)
        #     self.bullets.add(new_bullet)
        #     self.sound_shoot.play()
        if len(self.bullets) < self.settings.bullets_allowed:
            new_bullet = Bullet(self)
            # Если активны усиленные снаряды, делаем их больше
            if self.settings.bullet_power_active:
                new_bullet.rect.width = 8
                new_bullet.rect.height = 30
                new_bullet.is_powered = True
            self.bullets.add(new_bullet)
            self.sound_shoot.play()

    def _update_bullets(self):
        """Обновляет позиции снарядов и уничтожает старые снаряды."""
        
        self.bullets.update()

        # Удаление снарядов, вышедших за край экрана.
        for bullet in self.bullets.copy():
            if bullet.rect.bottom <= 0:
                self.bullets.remove(bullet)
            # чтобы увидеть число снарядов в терминале print(len(self.bullets))
        
        self._check_bullet_alien_collisions()
        
    def _check_bullet_alien_collisions(self):
        """Обработка коллизий снарядов с пришельцами."""
        # Создаем временную группу для обычных снарядов
        normal_bullets = pygame.sprite.Group()
        for bullet in self.bullets:
            if not (hasattr(bullet, 'is_powered') and bullet.is_powered):
                normal_bullets.add(bullet)

        # Удаление снарядов и пришельцев, участвующих в коллизиях.
        collisions = pygame.sprite.groupcollide(normal_bullets, self.aliens, True, True)
            
        if collisions:
            for aliens_list in collisions.values():
                self.stats.score += self.settings.alien_points * len(aliens_list)
                # Генерация бонусов с шансом 10% за каждого убитого пришельца
                for alien in aliens_list:
                    if random.random() < 0.1:  # 10% шанс
                        bonus = Bonus(self, alien)
                        self.bonuses.add(bonus)
            
            self.sb.prep_score()
            self.sb.check_high_score()
            self.sound_hit.play()

        self._check_powered_bullet_collisions()

        if not self.aliens:
            # Уничтожение существующих снарядов и создание нового флота.
            self.bullets.empty()
            self._create_fleet()
            self.settings.increase_speed()

            self.stats.level += 1
            self.sb.prep_level()

    def _check_powered_bullet_collisions(self):
        """Проверяет столкновения усиленных снарядов с пришельцами."""
        if not self.settings.bullet_power_active:
            return
            
        # Создаем копию группы усиленных снарядов для безопасной итерации
        powered_bullets = [bullet for bullet in self.bullets 
                        if hasattr(bullet, 'is_powered') and bullet.is_powered]
        
        for bullet in powered_bullets:
            # Находим всех пришельцев, с которыми столкнулся снаряд
            collisions = pygame.sprite.spritecollide(bullet, self.aliens, False)
            
            if collisions:
                killed_aliens = []
                for alien in collisions:
                    # Проверяем, не убит ли уже этот пришелец
                    if alien.alive():
                        alien.kill()
                        killed_aliens.append(alien)
                
                if killed_aliens:
                    # Начисляем очки за всех убитых пришельцев
                    self.stats.score += self.settings.alien_points * len(killed_aliens)
                    
                    # Генерация бонусов с шансом 10%
                    for alien in killed_aliens:
                        if random.random() < 0.1:  # 10% шанс
                            bonus = Bonus(self, alien)
                            self.bonuses.add(bonus)
                    
                    # Обновляем счет
                    self.sb.prep_score()
                    self.sb.check_high_score()
                    self.sound_hit.play()

    def _update_aliens(self):
        """Обновляет позиции всех пришельцев во флоте."""
        self._check_fleet_edges()
        self.aliens.update()

        # Проверка коллизий "пришелец - корабль"
        if pygame.sprite.spritecollideany(self.ship, self.aliens):
            self._ship_hit() 

        # Проверить, добрались ли пришельцы до нижнего края экрана.
        self._check_aliens_bottom()

    def _ship_hit(self):
        """Обрабатывает столкновение корябля с пришельцем."""
        if self.stats.ships_left > 0:    
            # Уменьшение ships_left
            self.stats.ships_left -= 1
            self.sb.prep_ships()
            self.sound_heart.play()

            # Очистка списка пришельцев и снарядов
            self.aliens.empty()
            self.bullets.empty()

            # Создание нового флота и размещение корябля в центре
            self._create_fleet()
            self.ship.center_ship()

            # Пауза
            sleep(0.5)
        else:
            self.stats.game_active = False
            pygame.mouse.set_visible(True)
            self.sound_gameover.play()

    def _check_bonus_collision(self):
        """Проверяет столкновения корабля с бонусами."""
        collisions = pygame.sprite.spritecollide(self.ship, self.bonuses, True)
        
        for bonus in collisions:
            bonus_type = bonus.apply_effect(self)
            
            # Можно добавить визуальный эффект или текст
            if bonus_type == "health":
                print("Бонус: +1 жизнь!")
            elif bonus_type == "power_bullet":
                print("Бонус: Усиленные снаряды на 10 секунд!")

    def _check_aliens_bottom(self):
        """Проверяет, дабрались ли пришельцы до нижнего края экрана."""
        screen_rect = self.screen.get_rect()
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= screen_rect.bottom:
                # Происходит то же, что при столкновении с кораблем.
                self._ship_hit()
                break

    def _create_fleet(self):
        """Создание флота пришельцев."""
        # Создание пришельца и вычисление количества пришельцев в ряду.
        # Интервал между соседними пришельцами равен ширине пришельца.
        alien = Alien(self)
        alien_width, alien_height = alien.rect.size
        available_space_x = self.settings.screen_width - (2*alien_width)
        number_aliens_x = available_space_x // (2 * alien_width)

        """Определятет количество рядов, помещающихся на экране."""
        ship_height = self.ship.rect.height
        available_space_y = (self.settings.screen_height - (3 * alien_height) - ship_height)
        number_rows = available_space_y // (2 * alien_height)

        # Создание первого ряда пришельцев.
        for row_number in range(number_rows):    
            for alien_number in range(number_aliens_x):
                self._create_alien(alien_number, row_number)

    def _create_alien(self, alien_number, row_number):
        """Создание пришельца и размещение его в ряду."""
        alien = Alien(self)
        alien_width, alien_height = alien.rect.size
        alien.x = alien_width + 2 * alien_width * alien_number
        alien.rect.x = alien.x
        alien.rect.y = alien.rect.height + 2 * alien.rect.height * row_number
        self.aliens.add(alien)

    def _check_fleet_edges(self):
        """Реагирует на достижение пришельцем края экрана."""
        for alien in self.aliens.sprites():
            if alien.check_edges():
                self._change_fleet_direction()
                break

    def _change_fleet_direction(self):
        """Опускает весь флот и меняет направление."""
        for alien in self.aliens.sprites():
            alien.rect.y += self.settings.fleet_drop_speed
        self.settings.fleet_direction *= -1


    def save_game(self):
        """Сохранить текущий прогресс игры."""
        game_data = {
            "level": self.stats.level,
            "score": self.stats.score,
            "lives": self.stats.ships_left,
            "game_active": self.stats.game_active,
            "bullet_power_time": self.settings.bullet_power_time,
            "bullet_power_active": self.settings.bullet_power_active
        }
        try:
            with open(self.save_filename, "wb") as f:
                pickle.dump(game_data, f)
            print(f"Игра сохранена в {self.save_filename}")
        except Exception as e:
            print(f"Ошибка при сохранении: {e}")

    def load_game(self):
        """Загрузить сохраненный прогресс игры."""
        try:
            with open(self.save_filename, "rb") as f:
                game_data = pickle.load(f)
            
            # Восстановление состояния игры
            self.stats.level = game_data["level"]
            self.stats.score = game_data["score"]
            self.stats.ships_left = game_data["lives"]
            self.stats.game_active = game_data["game_active"]

            self.settings.bullet_power_time = game_data.get("bullet_power_time", 0)
            self.settings.bullet_power_active = game_data.get("bullet_power_active", False)
            
            # Обновление интерфейса
            self.sb.prep_score()
            self.sb.prep_level()
            self.sb.prep_ships()
            
            # Очистка текущих объектов
            self.aliens.empty()
            self.bullets.empty()
            
            # Создание нового флота
            self._create_fleet()
            self.ship.center_ship()
            
            # Скрыть курсор если игра активна
            if self.stats.game_active:
                pygame.mouse.set_visible(False)
            
            print(f"Игра загружена из {self.save_filename}")
            return True
        except FileNotFoundError:
            print("Файл сохранения не найден")
        except Exception as e:
            print(f"Ошибка при загрузке: {e}")
        return False

    def _update_screen(self):
        """Update images on the screen, and flip to the new screen."""
        self.screen.fill(self.settings.bg_color)
        self.ship.blitme()

        for bullet in self.bullets.sprites():
            bullet.draw_bullet()
        self.aliens.draw(self.screen)  

        # Отрисовка бонусов
        for bonus in self.bonuses.sprites():
            bonus.draw_bonus()

        # Выводит информацию о счете
        self.sb.show_score()  

        # Кнопка Play отображается в том случае, если игра неактивна
        if not self.stats.game_active:
            self.play_button.draw_button()
        
        pygame.display.flip()


if __name__ == '__main__':
    
    ai = AlienInvasion()
    ai.run_game()
    