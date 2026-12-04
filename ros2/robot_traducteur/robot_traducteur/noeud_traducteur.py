# Le fichier montre comment lancer le nœud ROS2 « traducteur » pour écouter les phrases en français et publier la traduction. Il réutilise exactement la même chaîne IA que le tableau de bord.
"""Nœud « traducteur » : écoute /texte_entree, appelle la chaîne IA, publie sur /traduction.

Entrée  : /texte_entree  (std_msgs/String)  une phrase en français
Sortie  : /traduction    (std_msgs/String)  le résultat de traiter(), encodé en JSON

Le projet est trouvé grâce à la variable d'environnement ROBOT_TRADUCTEUR_DIR
(ou au paramètre ROS « projet_dir »).
"""
import json
import os
import sys
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

# Le nœud « traducteur » écoute le topic /texte_entree et publie le résultat de traiter() sur /traduction. Il lit le dossier du projet dans la variable d'environnement ROBOT_TRADUCTEUR_DIR (ou dans le paramètre ROS « projet_dir ») : c'est là que se trouvent ia/ et donnees/.
class Traducteur(Node):
    def __init__(self):
        super().__init__('traducteur')
        self.declare_parameter('projet_dir', os.environ.get('ROBOT_TRADUCTEUR_DIR', ''))
        self.declare_parameter('langue_forcee', '')  # '' = le LLM décide, sinon 'anglais' ou 'darija'

        projet = self.get_parameter('projet_dir').value
        if not projet or not os.path.isdir(projet):
            raise RuntimeError(
                "Dossier du projet introuvable : définir ROBOT_TRADUCTEUR_DIR "
                "(ex. export ROBOT_TRADUCTEUR_DIR=~/Téléchargements/robot-traducteur)")
        # Le projet utilise des chemins relatifs (base de données, config) : on s'y place.
        os.chdir(projet)
        sys.path.insert(0, projet)
        from ia.pipeline import traiter  # import après avoir réglé le chemin
        self._traiter = traiter

        self.pub = self.create_publisher(String, '/traduction', 10)
        self.sub = self.create_subscription(String, '/texte_entree', self.on_texte, 10)
        self.get_logger().info(f'Prêt. Projet : {projet}. En attente de phrases sur /texte_entree')
    # Fonction de rappel pour recevoir les phrases en français, les traiter et publier le résultat en JSON sur /traduction
    def on_texte(self, msg):
        texte = msg.data.strip()
        if not texte:
            return
        langue = self.get_parameter('langue_forcee').value or None
        self.get_logger().info(f'Reçu : « {texte} »')
        debut = time.perf_counter()
        try:
            resultat = self._traiter(texte=texte, canal='ros2', langue_forcee=langue)
        except Exception as e:  # le nœud ne doit pas s'arrêter sur une phrase
            self.get_logger().error(f'Échec du traitement : {e}')
            return
        sortie = String()
        sortie.data = json.dumps(resultat, ensure_ascii=False, default=str)
        self.pub.publish(sortie)
        self.get_logger().info(
            f"{resultat.get('langue')} : {resultat.get('traduction')} "
            f"({time.perf_counter() - debut:.1f} s)")

# la fonction main vas montrer comment lancer le nœud ROS2 « traducteur » pour écouter les phrases en français et publier la traduction. Il réutilise exactement la même chaîne IA que le tableau de bord.
def main(args=None):
    rclpy.init(args=args)
    try:
        noeud = Traducteur()
    except RuntimeError as e:
        print(f'[traducteur] {e}')
        rclpy.try_shutdown()
        return
    try:
        rclpy.spin(noeud)
    except KeyboardInterrupt:
        pass
    finally:
        noeud.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
