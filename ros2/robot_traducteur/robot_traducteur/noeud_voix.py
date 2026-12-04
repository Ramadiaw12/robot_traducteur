"""Nœud « voix » : écoute /traduction et joue le fichier audio de la réponse.

À lancer là où se trouve le haut-parleur. Il lit le chemin du fichier dans le champ
« audio_sortie » du JSON : le fichier doit donc être accessible sur cette machine.
"""
import json
import os
import shutil
import subprocess

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

# Lecteurs essayés dans l'ordre (le premier trouvé est utilisé)
LECTEURS = [
    ['aplay', '-q'],
    ['paplay'],
    ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet'],
]


class Voix(Node):
    def __init__(self):
        super().__init__('voix')
        self.declare_parameter('lecteur', '')  # forcer un lecteur : 'aplay', 'paplay' ou 'ffplay'
        self.lecteur = self._choisir_lecteur()
        if self.lecteur is None:
            self.get_logger().error('Aucun lecteur audio trouvé (aplay, paplay, ffplay).')
        self.create_subscription(String, '/traduction', self.on_traduction, 10)
        self.get_logger().info('Prêt. En attente de messages sur /traduction')

    def _choisir_lecteur(self):
        force = self.get_parameter('lecteur').value
        for commande in LECTEURS:
            if force and commande[0] != force:
                continue
            if shutil.which(commande[0]):
                return commande
        return None

    def on_traduction(self, msg):
        try:
            resultat = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().warning('Message ignoré : ce n\'est pas du JSON.')
            return
        self.get_logger().info(f"Traduction ({resultat.get('langue')}) : {resultat.get('traduction')}")
        audio = resultat.get('audio_sortie')
        if not audio or not os.path.isfile(audio):
            self.get_logger().warning(
                'Pas de fichier audio à jouer (la voix a échoué, ou le fichier est sur une autre machine).')
            return
        if self.lecteur is None:
            return
        subprocess.run(self.lecteur + [audio], check=False)


def main(args=None):
    rclpy.init(args=args)
    noeud = Voix()
    try:
        rclpy.spin(noeud)
    except KeyboardInterrupt:
        pass
    finally:
        noeud.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
