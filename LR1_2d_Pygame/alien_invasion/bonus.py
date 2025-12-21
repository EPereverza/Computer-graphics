import pygame
from pygame.sprite import Sprite
import random

class Bonus(Sprite):
    """Класс для представления бонусов в игре."""
    
    def __init__(self, ai_game, alien=None):
        """Инициализирует бонус и задает его начальную позицию."""
        super().__init__()
        self.screen = ai_game.screen
        self.settings = ai_game.settings
        self.stats = ai_game.stats
        self.sb = ai_game.sb
        
        # Задаем тип бонуса случайным образом, но с разной вероятностью
        # 0 - восстановление жизни, 1 - усиленные снаряды
        rand = random.random()
        if rand < 0.5:  # 50% шанс на восстановление жизни
            self.bonus_type = 'health'
        else:  # 50% шанс на усиленные снаряды
            self.bonus_type = 'power_bullet'
        
        # Создаем поверхность для бонуса
        if self.bonus_type == 'health':
            # Бонус здоровья - уменьшенная иконка корабля
            self.image = pygame.Surface((20, 30))
            self.image.fill((50, 255, 50))  # Зеленый цвет для здоровья
            
            # Рисуем простую иконку корабля
            pygame.draw.polygon(self.image, (255, 255, 255), 
                              [(10, 0), (0, 30), (20, 30)])
            pygame.draw.rect(self.image, (255, 255, 255), (8, 20, 4, 10))
            
        else:  # power_bullet
            # Усиленные снаряды - красный увеличенный снаряд
            self.image = pygame.Surface((8, 20))
            self.image.fill((255, 50, 50))  # Красный цвет
            
            # Делаем снаряд больше и ярче
            pygame.draw.rect(self.image, (255, 100, 100), (0, 0, 8, 20))
            pygame.draw.rect(self.image, (255, 200, 200), (2, 2, 4, 16))
        
        self.rect = self.image.get_rect()
        
        # Устанавливаем начальную позицию
        if alien:
            # Если бонус выпадает из убитого пришельца
            self.rect.centerx = alien.rect.centerx
            self.rect.top = alien.rect.bottom
        else:
            # На случай генерации бонуса другим способом
            self.rect.x = random.randint(0, self.settings.screen_width - self.rect.width)
            self.rect.y = 0
        
        # Сохраняем точную горизонтальную позицию
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        
        # Скорость падения бонуса
        self.speed = 1.0
    
    def update(self):
        """Перемещает бонус вниз по экрану."""
        self.y += self.speed
        self.rect.y = self.y
        self.rect.x = self.x
        
        # Удаляем бонус, если он упал за нижний край экрана
        if self.rect.top > self.settings.screen_height:
            self.kill()
    
    def apply_effect(self, ai_game):
        """Применяет эффект бонуса к игре."""
        if self.bonus_type == 'health':
            # Восстановление жизни
            if self.stats.ships_left < self.settings.ship_limit:
                self.stats.ships_left += 1
                self.sb.prep_ships()
                # Воспроизведение звука (нужно добавить в основной файл)
                if hasattr(ai_game, 'sound_bonus'):
                    ai_game.sound_bonus.play()
            return "health"
            
        elif self.bonus_type == 'power_bullet':
            # Активация усиленных снарядов на 10 секунд
            ai_game.settings.bullet_power_time = 600  # 600 кадров = 10 сек при 60 FPS
            ai_game.settings.bullet_power_active = True
            # Воспроизведение звука (нужно добавить в основной файл)
            if hasattr(ai_game, 'sound_power'):
                ai_game.sound_power.play()
            return "power_bullet"
    
    def draw_bonus(self):
        """Рисует бонус на экране."""
        self.screen.blit(self.image, self.rect)
        
        # Добавляем простую анимацию - мерцание
        current_time = pygame.time.get_ticks()
        if (current_time // 200) % 2 == 0:  # Мерцание каждые 200 мс
            pygame.draw.rect(self.screen, (255, 255, 255), 
                           self.rect, 1)  # Белая обводка