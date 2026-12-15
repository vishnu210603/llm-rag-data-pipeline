from abc import ABC, abstractmethod
class BaseConnector(ABC):
    @property
    @abstractmethod
    def name(self):
        pass
    @property
    @abstractmethod
    def dialect(self):
        pass
    @abstractmethod
    def execute(self, query, params=None, max_rows=1000):
        pass
    @abstractmethod
    def health_check(self):
        pass
    @abstractmethod
    def discover_schema(self):
        pass
