from django.db import models

class Conversation(models.Model):
    title = models.CharField(max_length=255, default="New Conversation")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class Message(models.Model):
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Chef'),
    ]
    conversation = models.ForeignKey(Conversation, related_name='messages', on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    
    image = models.ImageField(upload_to='chef_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    parsed_json = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}"
